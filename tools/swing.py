"""日線波段（外資期貨方向）：每天收盤資料更新後算一次，輸出 data/swing.json，狀態在 data/swing_state.json，必要時 ntfy 推播。

規則（tools/trend_flow.py／flow_robust.py 的研究，2018/8～2026/12 回測）：
- 進場：外資期貨 z ≥ +1.5（data/foreign.json），或外資選擇權 z ≥ +1.5 且台指收盤在 60 日均線上
  （data/opt_foreign.json，opt_foreign.py），手上沒部位 → 下一個日盤開盤做多。
  外資期貨 z ≤ −1.5（轉空）的日子，選擇權 z 達標也不進場（和 signals.py 一致，2026/12/17 修正）。
- 初始停損：進場價 − 2×ATR20（訊號那天的日K ATR）。
- 移動停損：每天收盤後改成「進場以來最高價 − 3×ATR20」，只往上移。
- 出場：日K最低價碰到停損（以停損價出場，開盤就跳空過停損用開盤價），或 z ≤ −1.5 → 下一個日盤開盤出場。
- 口數：微台 = floor(資金 × min(2.5, 0.15 ÷ (2×ATR ÷ 價格)) × 濾網倍數 ÷ (價格×10))；正2 金額 = 資金 × min(2, 同上槓桿) ÷ 2。
  第二項是「停損一次最多虧資金 15%」的上限：波動大時自動減量。
- 半倉補倉（2026/12 加入）：半倉的單，收盤時停損已移到成本以上、且收盤賺到 +1R（R＝2×ATR）、明天不出場
  → 下一個日盤開盤補到全倉（補的那一半停損跟原本一樣）。只補一次；全倉單不加碼。
- 美股濾網（tools/usmkt.py，2026/12 加入）：訊號日看台股日期之前最後一個美股收盤。
  標普 500 二十天跌超過 5% → 這次訊號不進場；否則費半距 200 日線不到 +10% → 口數減半。資料缺就不套用。

日K用 data/tx_15m.csv 的日盤（session=day）合成，ATR20 用簡單平均的真實區間。
模擬部位照規則自動進出（假設你照做）；實際成交價不同沒關係，停損價以規則為準。
環境變數：SWING_CAPITAL（預設 400000）、SWING_LEV（2.5）、SWING_RISK（0.15）、NTFY_TOPIC／NTFY_TOKEN／NTFY_SERVER、
         SWING_LIVE=1 才真的推播（沒設＝只寫 swing.json）。
用法：python tools/swing.py [--data DIR]
"""
import csv, json, math, os, sys, urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import usmkt  # noqa: E402
from datetime import datetime, timezone, timedelta

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TPE = timezone(timedelta(hours=8))
ENTER_Z, EXIT_Z = 1.5, -1.5
OPT_MA = 60  # 選擇權訊號要台指收盤在這條均線上
INIT_K, TRAIL_K = 2.0, 3.0
MULT = 10  # 微台每點 10 元


def env_f(k, d):
    try:
        return float(os.environ.get(k, d))
    except ValueError:
        return d


def daily_bars(path):
    """tx_15m.csv 日盤 → [{d,o,h,l,c}]，按日期排序。"""
    days = {}
    with open(path, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r.get("session") != "day":
                continue
            d = r["time"][:10]
            o, h, l, c = (float(r[k]) for k in ("open", "high", "low", "close"))
            b = days.get(d)
            if b is None:
                days[d] = {"d": d, "o": o, "h": h, "l": l, "c": c, "first": r["time"], "last": r["time"]}
            else:
                if r["time"] < b["first"]:
                    b["o"], b["first"] = o, r["time"]
                if r["time"] > b["last"]:
                    b["c"], b["last"] = c, r["time"]
                b["h"], b["l"] = max(b["h"], h), min(b["l"], l)
    out = [days[d] for d in sorted(days)]
    for b in out:
        b.pop("first"); b.pop("last")
    return out


def add_atr(bars, n=20):
    for i, b in enumerate(bars):
        b["atr"] = None
        if i >= n:
            tr = [max(bars[k]["h"] - bars[k]["l"], abs(bars[k]["h"] - bars[k - 1]["c"]), abs(bars[k]["l"] - bars[k - 1]["c"]))
                  for k in range(i - n + 1, i + 1)]
            b["atr"] = sum(tr) / n
    return bars


def z_by_date(fj):
    z = {h["date"]: h["z"] for h in fj.get("history", []) if h.get("z") is not None}
    if fj.get("date") and fj.get("z") is not None:
        z[fj["date"]] = fj["z"]
    return z


def size(capital, price, atr, lev=2.5, risk=0.15):
    """回傳 (微台口數, 正2 金額, 實際用的槓桿上限, 停損一次虧損% @微台)。"""
    stop_pct = INIT_K * atr / price
    lev_cap = min(lev, risk / stop_pct) if stop_pct > 0 else lev
    q = int(capital * lev_cap / (price * MULT))
    etf = round(capital * min(2.0, lev_cap) / 2 / 1000) * 1000
    loss_pct = q * INIT_K * atr * MULT / capital * 100 if capital else 0
    return q, etf, lev_cap, loss_pct


def why_enter(z, oz):
    parts = []
    if z is not None and z >= ENTER_Z:
        parts.append(f"外資期貨 z {z:+.2f}")
    if oz is not None and oz >= ENTER_Z:
        parts.append(f"外資選擇權 z {oz:+.2f}（台指在季線上）")
    return "、".join(parts) + "（≥+1.5）"


def step(state, bars, zmap, ozmap=None, filt=None):
    """把狀態推進到最後一根日K。回傳這次發生的事件。ozmap＝外資選擇權 z（≥+1.5 也進場）。
    filt(訊號日)＝美股濾網（usmkt.risk_filter），skip 就不進場、size 乘在口數上；None＝不套用。"""
    ev = []
    ozmap = ozmap or {}
    idx = {b["d"]: i for i, b in enumerate(bars)}
    last_done = state.get("lastBar")
    start = idx[last_done] + 1 if last_done in idx else 0
    if last_done and last_done not in idx:
        start = next((i for i, b in enumerate(bars) if b["d"] > last_done), len(bars))
    for i in range(start, len(bars)):
        b = bars[i]
        pend = state.get("pending")
        pos = state.get("pos")
        # 1. 開盤：執行昨天決定的進／出場
        if pend and pend["action"] == "enter" and not pos:
            e = b["o"]
            pos = {"entryDate": b["d"], "entry": e, "atr0": pend["atr"], "stop": round(e - INIT_K * pend["atr"]),
                   "high": e, "signalDate": pend["signalDate"], "z": pend.get("z"), "size": pend.get("size", 1.0)}
            state["pos"] = pos
            ev.append({"type": "entered", "date": b["d"], "price": e, "stop": pos["stop"]})
            state["pending"] = None
        elif pend and pend["action"] == "exit" and pos:
            ev.append(close_pos(state, b["d"], b["o"], "外資 z ≤ −1.5"))
            pos = None
            state["pending"] = None
        elif pend and pend["action"] == "topup" and pos and "top" not in pos:
            pos["top"] = {"date": b["d"], "px": b["o"], "size": round(1.0 - pos.get("size", 1.0), 2)}
            ev.append({"type": "topped", "date": b["d"], "price": b["o"]})
            state["pending"] = None
        elif pend:
            state["pending"] = None
        # 2. 盤中：碰停損
        pos = state.get("pos")
        if pos and b["l"] <= pos["stop"]:
            px = min(pos["stop"], b["o"])
            ev.append(close_pos(state, b["d"], px, "碰到停損" + ("（開盤跳空）" if b["o"] < pos["stop"] else "")))
            pos = None
        # 3. 收盤：更新移動停損、決定明天
        if pos:
            pos["high"] = max(pos["high"], b["h"])
            if b["atr"]:
                new = round(pos["high"] - TRAIL_K * b["atr"])
                if new > pos["stop"]:
                    pos["stop"] = new
                    ev.append({"type": "trail", "date": b["d"], "stop": new})
        z = zmap.get(b["d"])
        oz = ozmap.get(b["d"])
        ma = b.get("ma60") or (sum(x["c"] for x in bars[i - OPT_MA + 1:i + 1]) / OPT_MA if i >= OPT_MA - 1 else None)
        if oz is not None and oz >= ENTER_Z and not (ma and b["c"] > ma):
            oz = None   # 選擇權訊號只在台指收盤 > 60 日線時算
        if z is not None and z <= EXIT_Z:
            oz = None   # 外資期貨轉空的日子不看選擇權訊號（signals.py 同樣條件）
        go = (z is not None and z >= ENTER_Z) or (oz is not None and oz >= ENTER_Z)
        if pos and z is not None and z <= EXIT_Z:
            state["pending"] = {"action": "exit", "signalDate": b["d"], "z": z}
            ev.append({"type": "exit_signal", "date": b["d"], "z": z})
        elif pos and pos.get("size", 1.0) < 1 and "top" not in pos and pos["stop"] >= pos["entry"] \
                and b["c"] - pos["entry"] >= INIT_K * pos["atr0"]:
            state["pending"] = {"action": "topup", "signalDate": b["d"], "R": round((b["c"] - pos["entry"]) / (INIT_K * pos["atr0"]), 2)}
            ev.append({"type": "topup_signal", "date": b["d"]})
        elif not pos and go and b["atr"]:
            f = filt(b["d"]) if filt else None
            if f and f["skip"]:
                ev.append({"type": "skipped", "date": b["d"], "z": z, "oz": oz, "why": why_enter(z, oz), "filter": f["text"]})
            else:
                state["pending"] = {"action": "enter", "signalDate": b["d"], "z": z, "oz": oz, "why": why_enter(z, oz),
                                     "atr": b["atr"], "close": b["c"], "size": f["size"] if f else 1.0,
                                     "filter": f["text"] if f else None}
                ev.append({"type": "enter_signal", "date": b["d"], "z": z, "oz": oz})
        state["lastBar"] = b["d"]
    return ev


def add_ma60(bars, data_dir):
    """tx_15m.csv 只有約 1～2 個月：用 data/tx_1d.csv（signals.py 滾動保存）補長，算每根的 60 日均線（b[\"ma60\"]）。"""
    closes = {}
    p = os.path.join(data_dir, "tx_1d.csv")
    if os.path.exists(p):
        for r in csv.DictReader(open(p, encoding="utf-8")):
            closes[r["time"]] = float(r["close"])
    for b in bars:
        closes[b["d"]] = b["c"]
    ds = sorted(closes)
    pos = {d: i for i, d in enumerate(ds)}
    for b in bars:
        i = pos[b["d"]]
        b["ma60"] = sum(closes[d] for d in ds[i - OPT_MA + 1:i + 1]) / OPT_MA if i >= OPT_MA - 1 else None
    return bars


def close_pos(state, d, px, why):
    pos = state["pos"]
    pts = px - pos["entry"]
    risk = INIT_K * pos["atr0"]
    top = pos.get("top")
    R = pts / risk if risk else 0.0
    addR = (px - top["px"]) / risk if top and risk else 0.0
    tr = {"entryDate": pos["entryDate"], "entry": pos["entry"], "exitDate": d, "exit": px, "pts": round(pts),
          "R": round(R, 2) if risk else None, "why": why, "size": pos.get("size", 1.0), "top": top,
          "wR": round(R * pos.get("size", 1.0) + addR * (top["size"] if top else 0), 2)}
    state.setdefault("trades", []).append(tr)
    state["trades"] = state["trades"][-50:]
    state["pos"] = None
    return {"type": "closed", **tr}


def summary(state, bars, fj, capital, lev, risk, oj=None, filt=None):
    b = bars[-1]
    z = fj.get("z")
    oz = (oj or {}).get("z") if (oj or {}).get("date") == fj.get("date") else None
    fdate = fj.get("date")
    pos, pend = state.get("pos"), state.get("pending")
    q, etf, lev_cap, loss = size(capital, b["c"], b["atr"] or 0, lev, risk) if b["atr"] else (0, 0, 0, 0)
    fnow = filt(b["d"]) if filt else None     # 今天收盤若有訊號，會套用的美股濾網
    out = {"date": b["d"], "close": b["c"], "atr": round(b["atr"]) if b["atr"] else None,
           "atrPct": round(b["atr"] / b["c"] * 100, 2) if b["atr"] else None,
           "foreignDate": fdate, "z": z, "foreignText": fj.get("text"), "optZ": oz, "optText": (oj or {}).get("text"),
           "capital": capital, "pos": pos, "pending": pend, "trades": state.get("trades", [])[-10:],
           "usFilter": fnow,
           "rule": "外資期貨 z ≥ +1.5，或外資選擇權 z ≥ +1.5 且台指在 60 日線上，隔天開盤做多（標普 500 二十天跌超過 5% 不進場；費半距 200 日線不到 +10% 口數減半，半倉單停損過成本且賺 +1R 隔天補滿）；初始停損 −2×ATR20；移動停損＝進場後最高 −3×ATR20；z ≤ −1.5 隔天開盤出場",
           "sizing": {"micro": q, "etf2": etf, "levCap": round(lev_cap, 2), "lossPctPerStop": round(loss, 1),
                      "note": f"微台＝資金×min({lev},停損上限{int(risk * 100)}%換算槓桿)÷契約值；正2＝資金×min(2,同)÷2"}}
    stale = fdate != b["d"]
    skipped = [e for e in state.get("_events", []) if e["type"] == "skipped" and e["date"] == b["d"]]
    if pend and pend["action"] == "enter":
        est = round(b["c"] - INIT_K * pend["atr"])
        k = pend.get("size", 1.0)
        qk = int(capital * lev_cap * k / (b["c"] * MULT)) if b["c"] else 0
        etfk = round(etf * k / 1000) * 1000
        lossk = qk * INIT_K * (b["atr"] or 0) * MULT / capital * 100 if capital else 0
        out["sizing"].update({"size": k, "microAdj": qk, "etf2Adj": etfk})
        out["status"], out["title"] = "enter", "日線波段｜明天開盤進場" + ("（口數減半）" if k < 1 else "")
        lines = [f"{pend.get('why') or why_enter(pend.get('z'), pend.get('oz'))} → 明天日盤 08:45 開盤做多",
                 f"建議：微台 {qk} 口，或正2 約 {etfk:,} 元" + ("（波動大，已自動減量）" if lev_cap < lev - 0.01 else "")
                 + (f"（費半弱，從 {q} 口減半）" if k < 1 else ""),
                 f"初始停損＝開盤價 − {round(INIT_K * pend['atr'])} 點（2×ATR；以今收 {b['c']:,.0f} 估約 {est:,}）",
                 f"停損一次約虧資金 {lossk:.0f}%（微台）"]
        if pend.get("filter"):
            lines.append("美股濾網：" + pend["filter"])
    elif skipped and not pos:
        e = skipped[-1]
        out["status"], out["title"] = "skip", "日線波段｜訊號被擋，明天不進場"
        lines = [f"{e['why']}，本來明天要做多",
                 f"但 {e['filter']}",
                 "標普 500 二十天跌超過 5% 時，外資轉多常常只是搶反彈（回測這種單平均 −0.2R）"]
    elif pend and pend["action"] == "topup" and pos:
        lev0 = min(lev, risk / (INIT_K * pos["atr0"] / pos["entry"])) if pos["atr0"] else lev
        full = int(capital * lev0 / (pos["entry"] * MULT))
        half = int(capital * lev0 * pos.get("size", 1.0) / (pos["entry"] * MULT))
        out["status"], out["title"] = "topup", "日線波段｜明天開盤補倉（半倉→全倉）"
        out["sizing"].update({"topFrom": half, "topTo": full, "topAdd": full - half})
        lines = [f"半倉單停損已移到 {pos['stop']:,}（≥ 進場價 {pos['entry']:,.0f}），今收 {b['c']:,.0f} 賺 {pend.get('R', 0):+.1f}R → 明天日盤 08:45 開盤補到全倉",
                 f"建議：微台從 {half} 口補到 {full} 口（加 {full - half} 口）" + ("；資金不夠補 1 口就不用補" if full - half <= 0 else ""),
                 f"補進來的口數停損一樣是 {pos['stop']:,}（之後照移動停損）；只補這一次",
                 "回測 10 次，補的那部分平均 +0.75R、8 次賺錢"]
    elif pend and pend["action"] == "exit":
        out["status"], out["title"] = "exit", "日線波段｜明天開盤出場"
        lines = [f"外資期貨 z {pend['z']:+.2f}（≤−1.5）→ 明天日盤開盤出場",
                 f"進場 {pos['entryDate'][5:]} @ {pos['entry']:,.0f}，今收 {b['c']:,.0f}（{b['c'] - pos['entry']:+,.0f} 點）"]
    elif pos:
        out["status"], out["title"] = "hold", "日線波段｜持有中"
        r = (b["c"] - pos["entry"]) / (INIT_K * pos["atr0"])
        lines = [f"停損改到 {pos['stop']:,}（進場後最高 {pos['high']:,.0f} − 3×ATR）"
                 + (f"；{pos['top']['date'][5:]} 已補到全倉" if pos.get("top") else "；這筆是半倉（停損過成本且賺 +1R 時補滿）" if pos.get("size", 1.0) < 1 else ""),
                 f"進場 {pos['entryDate'][5:]} @ {pos['entry']:,.0f}，今收 {b['c']:,.0f}（{b['c'] - pos['entry']:+,.0f} 點，{r:+.1f}R）",
                 f"外資 z {z:+.2f}，≤−1.5 才出場" if z is not None else "外資資料缺"]
    else:
        out["status"], out["title"] = "flat", "日線波段｜今天沒訊號"
        lines = [(f"外資期貨 z {z:+.2f}" + (f"、選擇權 z {oz:+.2f}" if oz is not None else "") + "（期貨 z ≥+1.5，或選擇權 z ≥+1.5 且台指在季線上，才進場）") if z is not None else "外資資料缺",
                 f"空手，資金放貨幣基金；現在若有訊號：微台 {q} 口／正2 約 {etf:,} 元"]
        if z is not None and z <= EXIT_Z and oz is not None and oz >= ENTER_Z:
            lines.append("選擇權 z 達標，但外資期貨 z ≤ −1.5（外資轉空）→ 不進場")
        if fnow:
            lines.append("美股濾網：" + fnow["text"])
    if stale:
        lines.append(f"⚠ 外資資料日期 {fdate} 和今天日K {b['d']} 不同，訊號可能還沒更新")
    closed = [e for e in state.get("_events", []) if e["type"] == "closed"]
    for c in closed:
        lines.insert(0, f"已出場 {c['exitDate'][5:]} @ {c['exit']:,.0f}（{c['why']}）：{c['pts']:+,} 點，{c['R']:+.2f}R")
    out["message"] = "\n".join(lines)
    out["stale"] = stale
    out["updated"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    return out


def send(title, msg, prio=3):
    topic = os.environ.get("NTFY_TOPIC")
    if not topic or os.environ.get("SWING_LIVE") != "1":
        return False, "沒開推播（SWING_LIVE≠1 或沒 NTFY_TOPIC）"
    server = os.environ.get("NTFY_SERVER", "https://ntfy.sh").rstrip("/")
    body = {"topic": topic, "title": title, "message": msg, "priority": prio, "tags": ["calendar"]}
    if os.environ.get("NOTIFY_CLICK"):
        body["click"] = os.environ["NOTIFY_CLICK"]
    hdr = {"Content-Type": "application/json"}
    if os.environ.get("NTFY_TOKEN"):
        hdr["Authorization"] = "Bearer " + os.environ["NTFY_TOKEN"]
    try:
        req = urllib.request.Request(server, data=json.dumps(body, ensure_ascii=False).encode(), headers=hdr, method="POST")
        with urllib.request.urlopen(req, timeout=15) as r:
            return 200 <= r.status < 300, f"HTTP {r.status}"
    except Exception as e:  # noqa
        return False, f"{type(e).__name__}: {e}"


def run(data_dir):
    bars = add_atr(daily_bars(os.path.join(data_dir, "tx_15m.csv")))
    add_ma60(bars, data_dir)
    fj = json.load(open(os.path.join(data_dir, "foreign.json"), encoding="utf-8"))
    sp = os.path.join(data_dir, "swing_state.json")
    state = json.load(open(sp, encoding="utf-8")) if os.path.exists(sp) else {}
    if not state:   # 第一次：從最後一根開始，不回溯（避免依舊資料自動「進場」）
        state = {"lastBar": bars[-2]["d"] if len(bars) > 1 else None, "pos": None, "pending": None, "trades": []}
    try:
        oj = json.load(open(os.path.join(data_dir, "opt_foreign.json"), encoding="utf-8"))
    except Exception:  # noqa  沒有選擇權資料就只用期貨 z
        oj = {}
    ozmap = {h["date"]: h["z"] for h in oj.get("history", []) if h.get("z") is not None}
    spx, sox = usmkt.load(data_dir)
    filt = (lambda d: usmkt.risk_filter(spx, sox, d)) if (spx or sox) else None
    ev = step(state, bars, z_by_date(fj), ozmap, filt)
    state["_events"] = ev
    capital, lev, risk = env_f("SWING_CAPITAL", 400000), env_f("SWING_LEV", 2.5), env_f("SWING_RISK", 0.15)
    out = summary(state, bars, fj, capital, lev, risk, oj, filt)
    state.pop("_events", None)
    key = f"{out['date']}|{out['foreignDate']}|{out['status']}"
    if state.get("sentKey") != key and not out["stale"]:
        prio = 4 if out["status"] in ("enter", "exit", "skip", "topup") or any(e["type"] == "closed" for e in ev) else 3
        ok, msg = send(out["title"], out["message"], prio)
        out["push"] = msg
        if ok:
            state["sentKey"] = key
    json.dump(out, open(os.path.join(data_dir, "swing.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    json.dump(state, open(sp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return out


if __name__ == "__main__":
    d = os.path.join(ROOT, "data")
    if "--data" in sys.argv:
        d = sys.argv[sys.argv.index("--data") + 1]
    o = run(d)
    print(o["title"]); print(o["message"])
