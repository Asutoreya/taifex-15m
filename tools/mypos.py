"""使用者自己的台指部位提醒（不在規則系統裡的單，例如晚進）。

部位：環境變數 MY_POS（JSON，放 GitHub 的 repo secret：repo 和 Actions 紀錄都是公開的，secret 才會被遮掉）優先，沒有就讀 data/my_pos.json。
  {"dir": 1, "mul": 10, "qty": 1, "px": 30000, "date": "2026-01-05"}
  dir 1＝多單、-1＝空單；mul 10＝微台、50＝小台、200＝大台；date＝進場那天日盤的日期。
  不持有時把檔案刪掉或寫 {}。

停損算法和「日線波段規則」頁面的「我自己的台指部位」一樣：
  初始＝進場價 ∓ 2×ATR20（用進場日那根日K的 ATR）；之後每天收盤＝進場後最高（最低）價 ∓ 3×ATR20，只往有利方向移。
  日K與 ATR 取 data/signals.json 的 txBars（日盤）。
出場：日盤盤中碰到停損；多單外資期貨 z ≤ −1.5（空單 ≥ +1.5）隔天開盤出場。
停損只看日盤（2026/12/19 起，和規則回測一致）：夜盤碰到只提醒，隔天 08:45 開盤還過停損就開盤出。
空單例外（2026/12/20 起）：夜盤漲到「停損＋0.5×ATR」（夜盤緊急停損）就馬上回補。2017/5 起空單用這條從沒比只看日盤差，
  擋的是 2025/4/10、2026/11/24 那種夜裡 V 型反彈（research/swing_2026_12/gemini/r2_night_emergency.py）；多單夜盤跌的常會收回來，不用。

兩種模式：
  python tools/mypos.py daily     收盤資料更新後（update.yml）：每個交易日推播一次狀態（續抱／明天出場／已碰停損）。
  python tools/mypos.py intraday  盤中每 3 分鐘（intraday-loop.yml）：碰到停損、離停損不到 0.3 ATR、外資 z 轉向時立刻推播，每件事只推一次。
狀態（避免重複推播）在 data/mypos_state.json。
推播：NTFY_TOPIC；NOTIFY_LIVE=1 或 SWING_LIVE=1 才真的發，否則只印出。
測試：python tests/test_mypos.py
"""
import hashlib
import hmac
import json
import os
import sys
import urllib.request
from datetime import datetime, timezone, timedelta

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mktdays  # noqa: E402  休市日

TPE = timezone(timedelta(hours=8))
EXIT_Z, NEAR_Z = 1.5, 1.0
NEAR_ATR_DAILY, NEAR_ATR_INTRA = 0.5, 0.3
NIGHT_EMERG = 0.5   # 空單夜盤緊急停損＝停損 ＋ 0.5×ATR


def load_pos(data_dir):
    raw = os.environ.get("MY_POS", "").strip()
    if not raw:
        p = os.path.join(data_dir, "my_pos.json")
        raw = open(p, encoding="utf-8").read() if os.path.exists(p) else ""
    try:
        m = json.loads(raw) if raw else None
    except ValueError:
        return None
    if not m or not m.get("px") or not m.get("date"):
        return None
    return {"dir": 1 if int(m.get("dir", 1)) >= 0 else -1, "mul": int(m.get("mul", 10)),
            "qty": max(1, int(m.get("qty", 1))), "px": float(m["px"]), "date": str(m["date"])}


def calc(m, bars, z=None):
    """bars: [[date, high, low, close, atr], ...]（日盤，舊到新）。回傳停損、是否碰到、R、逐日紀錄（rows）等。"""
    B = [{"d": b[0], "h": b[1], "l": b[2], "c": b[3], "a": b[4]} for b in bars]
    if not B:
        return None
    side = m["dir"]
    prior = [b for b in B if b["d"] <= m["date"]]
    a0 = (prior[-1] if prior else B[0])["a"]
    stop0 = stop = m["px"] - side * 2 * a0
    ext, hit = m["px"], None
    unit = m["mul"] * m["qty"]
    rows = []
    for b in (b for b in B if b["d"] >= m["date"]):
        first = b["d"] == m["date"]
        prev = stop
        if not first and ((b["l"] <= stop) if side > 0 else (b["h"] >= stop)):
            hit = b
            rows.append({"d": b["d"], "h": b["h"], "l": b["l"], "c": b["c"], "atr": b["a"], "ext": ext, "trail": None,
                         "stop": round(stop), "moved": 0, "hit": True, "pnl": round((stop - m["px"]) * side * unit)})
            break
        trail = None
        if not first:
            if side > 0:
                ext = max(ext, b["h"]); trail = ext - 3 * b["a"]; stop = max(stop, trail)
            else:
                ext = min(ext, b["l"]); trail = ext + 3 * b["a"]; stop = min(stop, trail)
        rows.append({"d": b["d"], "h": b["h"], "l": b["l"], "c": b["c"], "atr": b["a"], "ext": ext,
                     "trail": round(trail) if trail is not None else None, "stop": round(stop), "moved": round(stop - prev),
                     "hit": False, "pnl": round((b["c"] - m["px"]) * side * unit)})
    last = B[-1]
    px = last["c"]
    zx = z is not None and (z <= -EXIT_Z if side > 0 else z >= EXIT_Z)
    zn = z is not None and not zx and (z <= -NEAR_Z if side > 0 else z >= NEAR_Z)
    # 停損要開始移動，進場後最高（最低）價要到哪裡（用最新 ATR 估）
    move_at = round(stop + side * 3 * last["a"])
    return {"stop": round(stop), "stop0": round(stop0), "hit": hit["d"] if hit else None, "close": px, "date": last["d"],
            "atr": last["a"], "a0": a0, "ext": ext, "moveAt": move_at, "rows": rows,
            "dist": round((px - stop) * side), "pnl": round((px - m["px"]) * side * unit),
            "R": round((px - m["px"]) * side / (2 * a0), 2), "z": z, "zExit": zx, "zNear": zn}


def change_lines(m, c):
    """今天和上一個交易日比：收盤、損益、ATR、停損怎麼變，以及停損為什麼動／不動。"""
    side = m["dir"]
    rows = [r for r in c["rows"] if not r["hit"]]
    out = []
    if not rows:
        return out
    t = rows[-1]
    if len(rows) >= 2:
        y = rows[-2]
        out.append(f"和 {y['d'][5:]} 比：收盤 {t['c'] - y['c']:+,.0f} 點、損益 {t['pnl'] - y['pnl']:+,} 元、"
                   f"ATR {y['atr']:,.0f}→{t['atr']:,.0f}、停損 {y['stop']:,}→{t['stop']:,}"
                   + ("（沒動）" if t["stop"] == y["stop"] else f"（{t['stop'] - y['stop']:+,}）"))
    hl = "最高" if side > 0 else "最低"
    if t["trail"] is not None:
        calc_s = f"進場後{hl} {t['ext']:,.0f} {'−' if side > 0 else '+'} 3×ATR {t['atr']:,.0f} ＝ {t['trail']:,}"
        if t["moved"]:
            out.append(f"停損上移：{calc_s}" if side > 0 else f"停損下移：{calc_s}")
        elif t["stop"] == c["stop0"]:
            out.append(f"停損沒動：{calc_s}，還{'低' if side > 0 else '高'}於初始停損 {c['stop0']:,}（進場價 {'−' if side > 0 else '+'} 2×ATR {c['a0']:,.0f}）")
        else:
            out.append(f"停損沒動：{calc_s}，沒有比現在的停損{'高' if side > 0 else '低'}（只往有利方向移）")
    out.append(f"進場後{hl}要{'超過' if side > 0 else '低於'} {c['moveAt']:,}（停損 {c['stop']:,} {'+' if side > 0 else '−'} 3×ATR），停損才會再{'往上' if side > 0 else '往下'}移")
    return out


def name(m):
    unit = {10: "微台", 50: "小台", 200: "大台"}.get(m["mul"], "台指")
    return f"我的{unit}{'多' if m['dir'] > 0 else '空'}單 {m['qty']} 口（{m['px']:,.0f}）"


def daily_msg(m, c):
    side = m["dir"]
    zs = f"{c['z']:+.2f}" if c["z"] is not None else "—"
    head = f"{c['date']} 收盤 {c['close']:,.0f}，損益 {c['pnl']:+,} 元（{c['R']:+.2f}R）"
    if c["hit"]:
        return 5, "已碰到停損", [f"{c['hit']} 盤中已碰到停損 {c['stop']:,}，照規則這筆已經出場。",
                                "還沒賣的話：下一個開盤（08:45）就出。", head]
    if c["zExit"]:
        return 5, "明天開盤出場", [f"外資期貨 z {zs}（{'≤ −1.5' if side > 0 else '≥ +1.5'}）→ 明天 08:45 日盤開盤出場。",
                                  "規則的多單這時會同一個開盤放空 1～2 天（你的單不在規則裡，要不要放空自己決定）。" if side > 0 else "",
                                  head, f"停損 {c['stop']:,}（只看日盤）"]
    lines = [head, f"停損 {c['stop']:,}（離收盤 {c['dist']:,} 點，ATR20 {c['atr']:,.0f}）：日盤盤中碰到就出，觸價單只掛日盤。"
             + (f"夜盤另外掛緊急停損 {round(c['stop'] + NIGHT_EMERG * c['atr']):,}（停損 ＋ 0.5 ATR）。" if side < 0 else ""),
             *change_lines(m, c),
             f"外資期貨 z {zs}：{'≤ −1.5' if side > 0 else '≥ +1.5'} 才出場。"]
    warn = []
    if c["dist"] < NEAR_ATR_DAILY * c["atr"]:
        warn.append(f"離停損不到 0.5 ATR")
    if c["zNear"]:
        warn.append(f"外資 z 接近出場線")
    if warn:
        return 4, "注意：" + "、".join(warn), lines
    return 3, "續抱", lines


def send(title, msg, prio=3):
    topic = os.environ.get("NTFY_TOPIC")
    live = os.environ.get("NOTIFY_LIVE") == "1" or os.environ.get("SWING_LIVE") == "1"
    if not topic or not live:
        return False, "沒開推播（NOTIFY_LIVE／SWING_LIVE≠1 或沒 NTFY_TOPIC）"
    title, msg = mktdays.fix_when(title), mktdays.fix_when(msg)
    server = os.environ.get("NTFY_SERVER", "https://ntfy.sh").rstrip("/")
    body = {"topic": topic, "title": title, "message": msg, "priority": prio, "tags": ["moneybag"],
            "click": os.environ.get("MYPOS_CLICK", "https://claude.ai/artifact/AfX9RR8YTM6on4ukpdgheq")}
    hdr = {"Content-Type": "application/json"}
    if os.environ.get("NTFY_TOKEN"):
        hdr["Authorization"] = "Bearer " + os.environ["NTFY_TOKEN"]
    try:
        req = urllib.request.Request(server, data=json.dumps(body, ensure_ascii=False).encode(), headers=hdr, method="POST")
        with urllib.request.urlopen(req, timeout=15) as r:
            return 200 <= r.status < 300, f"HTTP {r.status}"
    except Exception as e:  # noqa
        return False, f"{type(e).__name__}: {e}"


def read_json(p, default=None):
    try:
        return json.load(open(p, encoding="utf-8"))
    except Exception:  # noqa
        return default


def _h(text):
    """repo 是公開的：狀態檔只存雜湊（用 NTFY_TOPIC 當鑰匙，沒有鑰匙就猜不回部位）。"""
    key = (os.environ.get("NTFY_TOPIC") or os.environ.get("MY_POS") or "local").encode()
    return hmac.new(key, text.encode(), hashlib.sha256).hexdigest()[:16]


def pos_key(m):
    return _h(f"{m['dir']}|{m['mul']}|{m['qty']}|{m['px']:g}|{m['date']}")


def intraday_events(m, c, intra):
    """盤中：用 intraday.json 這一段（日盤或夜盤）的高低點和最新價。回傳 [(事件鍵, prio, 標題, 內容)]。"""
    ev = []
    if not intra or c["hit"]:
        return ev
    sess, last = intra.get("session") or {}, intra.get("last") or {}
    lo, hi, px = sess.get("low"), sess.get("high"), last.get("c")
    when = last.get("time", "")
    sname = sess.get("name", "")
    day = when[:10]
    side, stop, atr = m["dir"], c["stop"], c["atr"]
    if lo is not None and hi is not None:
        touched = lo <= stop if side > 0 else hi >= stop
        emerg = round(stop + NIGHT_EMERG * atr)
        if side < 0 and sname == "夜盤" and hi >= emerg:
            ev.append((f"nemg|{day}|{stop}", 5, "空單夜盤碰到緊急停損，現在回補",
                       f"夜盤最高 {hi:,.0f} 過了緊急停損 {emerg:,}（停損 {stop:,} ＋ 0.5 ATR，{when}）。\n"
                       "空單照規則現在就回補；緊急停損單沒掛的話現在就買回。"))
            return ev
        if touched and sname == "夜盤":
            ev.append((f"nhit|{day}|{stop}", 4, "夜盤過了停損價（停損只看日盤）",
                       f"夜盤{'最低' if side > 0 else '最高'} {lo if side > 0 else hi:,.0f} 過了停損 {stop:,}（{when}）。\n"
                       + ("停損只看日盤：現在不用動。明天 08:45 開盤還在停損外就開盤出場，日盤盤中碰到也出。" if side > 0 else
                        f"空單夜盤只看緊急停損 {emerg:,}（停損 ＋ 0.5 ATR）：還沒到就先不用動。明天 08:45 開盤還在停損上就開盤回補。")))
            return ev
        if touched:
            ev.append((f"hit|{stop}", 5, "碰到停損，出場",
                       f"{sname}盤中{'最低' if side > 0 else '最高'} {lo if side > 0 else hi:,.0f} 已碰到停損 {stop:,}（{when}）。\n"
                       "照規則這筆出場；停損單沒掛的話現在就出。"))
            return ev
    if px is not None and (px - stop) * side < NEAR_ATR_INTRA * atr:
        ev.append((f"near|{day}|{sname}|{stop}", 4, "接近停損",
                   f"{sname} {when} 價格 {px:,.0f}，離停損 {stop:,} 只剩 {abs(px - stop):,.0f} 點（不到 0.3 ATR）。\n" + ("停損只看日盤，夜盤先不用動；明天開盤還過停損就出。" if sname == "夜盤" else "日盤碰到就出，不要移停損。")))
    f = intra.get("foreign") or {}
    z = f.get("z")
    if z is not None and (z <= -EXIT_Z if side > 0 else z >= EXIT_Z):
        ev.append((f"z|{f.get('date')}", 5, "外資轉向，明天開盤出場",
                   f"外資期貨 z {z:+.2f}（{f.get('date')}）{'≤ −1.5' if side > 0 else '≥ +1.5'} → 下一個日盤 08:45 開盤出場。"))
    return ev


def run(mode, data_dir="data", now=None):
    m = load_pos(data_dir)
    if not m:
        print("沒有持倉設定（MY_POS／data/my_pos.json），略過")
        return []
    sig = read_json(os.path.join(data_dir, "signals.json"), {}) or {}
    fz = read_json(os.path.join(data_dir, "foreign.json"), {}) or {}
    z = fz.get("z", (sig.get("foreign") or {}).get("z"))
    c = calc(m, sig.get("txBars") or [], z)
    if not c:
        print("沒有日K資料，略過")
        return []
    sp = os.path.join(data_dir, "mypos_state.json")
    st = read_json(sp, {}) or {}
    if st.get("pos") != pos_key(m):
        st = {"pos": pos_key(m), "sent": {}}
    sent = st.setdefault("sent", {})
    sent = {_h(k) if "|" in k else k: v for k, v in sent.items()}
    st["sent"] = sent
    out = []
    if mode == "daily":
        prio, title, lines = daily_msg(m, c)
        key = f"daily|{c['date']}"
        if _h(key) not in sent:
            out.append((key, prio, title, "\n".join(x for x in lines if x)))
    else:
        out = [e for e in intraday_events(m, c, read_json(os.path.join(data_dir, "intraday.json"))) if _h(e[0]) not in sent]
    now = now or datetime.now(TPE).strftime("%Y-%m-%d %H:%M")
    for key, prio, title, msg in out:
        full = f"{name(m)}｜{title}"
        ok, why = send(full, msg, prio)
        # Actions 紀錄是公開的：只在本機（沒開推播）印內容
        print(f"部位提醒｜{title}：{'已推播' if ok else why}")
        if not os.environ.get("NTFY_TOPIC"):
            print(full + "\n" + msg)
        sent[_h(key)] = now
    if len(sent) > 60:
        st["sent"] = dict(sorted(sent.items(), key=lambda kv: kv[1])[-60:])
    st["updated"] = now   # 不存停損價、收盤等可以反推部位的數字
    with open(sp, "w", encoding="utf-8") as f:
        json.dump(st, f, ensure_ascii=False, indent=1)
    return out


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else "daily")
