"""日線波段三套規則的每日狀態（給「日線波段規則」artifact 與推播）：輸出 data/signals.json。

三套規則（研究在 tools/combo_study.py、tools/cftc_study.py；做空研究見 docstring 末）：
1. 台指做多（txLong）：外資期貨 z ≥ +1.5，或外資選擇權 z ≥ +1.5 且台指收盤在 60 日線上（opt_foreign.py）→ 隔天日盤開盤做多微台。
   選擇權進場（加季線條件）2018/8～2026/12 多 20 筆、平均 +0.88R；費半加這個進場反而大幅變差，所以只用在台指。
2. 費半兩倍做多（soxLong）：外資期貨 z ≥ +1.5 → 下一個美股交易日開盤；或美國散戶 z ≤ −1.5（CFTC 週二部位、週五公布）→ 下週一美股開盤。
3. 台指做空（txShort）：美國散戶 z ≥ +1.5（散戶大買）且台指收盤在 60 日均線下 → 公布後第一個日盤開盤放空微台。
4. 空手部位（etf）：台灣帳戶沒有微台多空單、美國帳戶沒有費半時，0050 收盤（還原）在自己的 60 日均線上
   → 台灣帳戶抱 0050、美國帳戶（複委託）抱 EWT；跌破就賣。期貨／費半要進場時先賣。
   回測 2018/8～2026/12：台灣帳戶 年化 37.4%→46.0%（回檔 −39%→−38%）；美國帳戶 45.7%→49.2%（每筆報酬×2 近似；改 2 倍每日重設＋年 3% 成本約 47.9%）；
   兩邊各半 40 萬→約 1,041 萬，0050 不動約 205 萬。季線換成月線／半年線／20-60 交叉結果相近；空手抱費半自己反而變差。
5. 外資轉空後放空（postShort）：台指做多因外資 z ≤ −1.5 出場時，同一個開盤放空台指，持有 2 個交易日，第 2 天之後的開盤回補
   （下一筆多單先進場就提早回補；不設停損）。2018/8～2026/12：36 筆，勝率約 70%，每筆平均 +0.6%（1 倍），前後兩段都成立；
   第 4 天以後效果消失。費半出場後放空沒有效果，不做。
共通停損：初始 2×ATR20，移動停損 3×ATR20（做多＝最高價−3ATR 只往上；做空＝最低價＋3ATR 只往下），盤中碰到就出（跳空用開盤價）。
出場訊號：做多＝外資 z ≤ −1.5；做空＝外資 z ≥ +1.5 或美國散戶 z ≤ −1.5；都在下一個開盤出。

狀態不存檔：每次從 LIVE_START（空手）照規則重跑到最後一根，結果可重現。
美國散戶 z：CFTC TFF 那斯達克100（代碼 20974+）NonRept 淨部位 2 週變化 ÷ 前 52 週「2 週變化」母體標準差。
資料：TX 日K＝data/tx_1d.csv（hist 起始＋tx_15m.csv 日盤）；費半＝Yahoo ^SOX 日K（data/sox_1d.csv）；CFTC＝data/cftc_nq.csv（由 data/hist/cftc_tff.csv 起始，每次抓今年檔補上）。
0050＝Yahoo 0050.TW 日K（data/etf_0050.csv，由 data/research/0050_1d.csv 起始）。
用法：python tools/signals.py [--data DIR] [--offline]
"""
import bisect, csv, io, json, os, sys, time, urllib.request, zipfile
from datetime import date, datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import swing  # noqa: E402  daily_bars / add_atr / send
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import opt_foreign  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIVE_START = "2026-12-10"
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36"}
NQ_CODE = "20974+"
NEAR = 1.0
KEEP = 400  # 日K 保留根數（MA60、ATR20 足夠）


def get(url, timeout=60):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout) as r:
        return r.read()


# ---------- 資料 ----------
def norm_date(raw):
    raw = (raw or "").strip().split()[0] if raw and raw.strip() else ""
    if "/" in raw:
        m, d, y = raw.split("/")
        return f"{int(y):04d}-{int(m):02d}-{int(d):02d}"
    return raw[:10]


def load_cftc(path):
    out = {}
    if os.path.exists(path):
        for r in csv.DictReader(open(path, encoding="utf-8")):
            out[r["date"]] = float(r["net"])
    return out


def seed_cftc(data_dir):
    """data/hist/cftc_tff.csv（研究用全歷史）→ {date: NonRept 淨部位}。"""
    p = os.path.join(data_dir, "hist", "cftc_tff.csv")
    out = {}
    if os.path.exists(p):
        for r in csv.DictReader(open(p, encoding="utf-8")):
            if r["CFTC_Contract_Market_Code"].strip() != NQ_CODE:
                continue
            try:
                out[norm_date(r["Report_Date_as_YYYY-MM-DD"])] = float(r["NonRept_Positions_Long_All"] or 0) - float(r["NonRept_Positions_Short_All"] or 0)
            except ValueError:
                pass
    return out


def fetch_cftc_year(y):
    b = get(f"https://www.cftc.gov/files/dea/history/fut_fin_txt_{y}.zip", 120)
    z = zipfile.ZipFile(io.BytesIO(b))
    out = {}
    for fn in z.namelist():
        rd = csv.DictReader(io.StringIO(z.read(fn).decode("latin-1")))
        norm = {f.strip().lower(): f for f in (rd.fieldnames or [])}
        code, dcol = norm.get("cftc_contract_market_code"), next((f for f in rd.fieldnames if "yyyy-mm-dd" in f.lower()), None)
        lo, sh = norm.get("nonrept_positions_long_all"), norm.get("nonrept_positions_short_all")
        for r in rd:
            if (r.get(code) or "").strip() == NQ_CODE:
                out[norm_date(r[dcol])] = float(r[lo] or 0) - float(r[sh] or 0)
    return out


def update_cftc(data_dir, offline, log):
    p = os.path.join(data_dir, "cftc_nq.csv")
    net = load_cftc(p) or seed_cftc(data_dir)
    if not offline:
        y = date.today().year
        for yy in ([y - 1, y] if not net or max(net) < f"{y - 1}-12-15" else [y]):
            try:
                net.update(fetch_cftc_year(yy)); log["cftc"] = f"ok {yy}"
            except Exception as e:  # noqa
                log["cftc"] = f"ERR {yy} {repr(e)[:150]}"
    with open(p, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["date", "net"])
        for d in sorted(net):
            w.writerow([d, int(net[d])])
    return net


def retail_z(net, k=2, win=52):
    ds = sorted(net); v = [net[d] for d in ds]; Z = {}
    for i in range(k + win, len(ds)):
        ch = [v[j] - v[j - k] for j in range(i - win, i)]
        m = sum(ch) / len(ch); sd = (sum((x - m) ** 2 for x in ch) / len(ch)) ** .5
        if sd:
            Z[ds[i]] = (v[i] - v[i - k]) / sd
    return Z


def release(d):
    y, m, dd = map(int, d.split("-"))
    return (date(y, m, dd) + timedelta(days=3)).isoformat()


def update_sox(data_dir, offline, log):
    p = os.path.join(data_dir, "sox_1d.csv")
    rows = {}
    for src in (os.path.join(data_dir, "hist", "sox_1d.csv"), p):
        if os.path.exists(src):
            for r in csv.DictReader(open(src, encoding="utf-8")):
                rows[r["time"]] = [float(r["open"]), float(r["high"]), float(r["low"]), float(r["close"])]
    if not offline:
        try:
            res = None
            for host in ("query1", "query2"):
                try:
                    res = json.loads(get(f"https://{host}.finance.yahoo.com/v8/finance/chart/%5ESOX?interval=1d&range=1y", 30))["chart"]["result"][0]
                    break
                except Exception as e:  # noqa
                    log["sox_" + host] = repr(e)[:150]
            q = res["indicators"]["quote"][0]; off = res["meta"].get("gmtoffset", 0)
            for i, ts in enumerate(res["timestamp"]):
                o, h, l, c = (q[k][i] for k in ("open", "high", "low", "close"))
                if None not in (o, h, l, c):
                    rows[datetime.fromtimestamp(ts + off, timezone.utc).strftime("%Y-%m-%d")] = [round(o, 2), round(h, 2), round(l, 2), round(c, 2)]
            log["sox"] = "ok"
        except Exception as e:  # noqa
            log["sox"] = "ERR " + repr(e)[:150]
    keep = sorted(rows)[-KEEP:]
    with open(p, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["time", "open", "high", "low", "close"])
        for d in keep:
            w.writerow([d] + rows[d])
    return swing.add_atr([{"d": d, "o": rows[d][0], "h": rows[d][1], "l": rows[d][2], "c": rows[d][3]} for d in keep])


def update_etf(data_dir, offline, log, sym="0050.TW"):
    """0050 日K（收盤與還原收盤）：data/etf_0050.csv。季線用還原收盤算，除息不會假跌破。"""
    p = os.path.join(data_dir, "etf_0050.csv")
    rows = {}
    for src in (os.path.join(data_dir, "research", "0050_1d.csv"), p):
        if os.path.exists(src):
            for r in csv.DictReader(open(src, encoding="utf-8")):
                try:
                    rows[r["date"]] = [float(r["close"]), float(r["adjclose"])]
                except (KeyError, ValueError):
                    pass
    if not offline:
        try:
            res = None
            for host in ("query1", "query2"):
                try:
                    res = json.loads(get(f"https://{host}.finance.yahoo.com/v8/finance/chart/{sym}?interval=1d&range=1y", 30))["chart"]["result"][0]
                    break
                except Exception as e:  # noqa
                    log["etf_" + host] = repr(e)[:150]
            q = res["indicators"]["quote"][0]; off = res["meta"].get("gmtoffset", 0)
            adj = (res["indicators"].get("adjclose") or [{}])[0].get("adjclose") or q["close"]
            fresh = {}
            for i, ts in enumerate(res["timestamp"]):
                if q["close"][i] is not None and adj[i] is not None:
                    fresh[datetime.fromtimestamp(ts + off, timezone.utc).strftime("%Y-%m-%d")] = [round(q["close"][i], 2), round(adj[i], 4)]
            # 還原價會因新的配息整段重算：抓到的一年蓋掉舊的，更早的照比例接上
            if fresh:
                f0 = min(fresh)
                if f0 in rows and rows[f0][1]:
                    k = fresh[f0][1] / rows[f0][1]
                    rows = {d: [v[0], round(v[1] * k, 4)] for d, v in rows.items() if d < f0}
                else:
                    rows = {d: v for d, v in rows.items() if d < f0}
                rows.update(fresh)
            log["etf"] = "ok"
        except Exception as e:  # noqa
            log["etf"] = "ERR " + repr(e)[:150]
    keep = sorted(rows)[-KEEP:]
    with open(p, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["date", "close", "adjclose"])
        for d in keep:
            w.writerow([d] + rows[d])
    return [{"d": d, "c": rows[d][0], "a": rows[d][1]} for d in keep]


def etf_state(etf, n=60):
    """每天：還原收盤是否在 n 日均線上。"""
    out = []
    for i, b in enumerate(etf):
        ma = sum(x["a"] for x in etf[i - n + 1:i + 1]) / n if i >= n - 1 else None
        out.append({"d": b["d"], "c": b["c"], "a": b["a"], "ma": ma, "above": ma is not None and b["a"] > ma,
                    "gap": (b["a"] / ma - 1) * 100 if ma else None})
    return out


def busy_on(d, systems):
    """d 那天收盤後，這些規則是否有部位（含明天要進場）。systems: [(pos, trades, pend)]。"""
    for pos, trades, pend in systems:
        if pos and pos["entryDate"] <= d:
            return True
        if any(t["entryDate"] <= d < t["exitDate"] for t in trades):
            return True
    return False


def sleeve(es, systems, pend_enter, last_bar_date):
    """空手部位狀態：want＝今天收盤後應不應該抱；action＝跟前一天比要買／賣／續抱／放現金。"""
    if not es or es[-1]["ma"] is None:
        return None
    cur, prev = es[-1], es[-2] if len(es) > 1 else None
    busy_now = busy_on(max(cur["d"], last_bar_date), systems) or pend_enter
    want = cur["above"] and not busy_now
    had = bool(prev and prev["above"] and not busy_on(prev["d"], systems))
    if pend_enter:
        action, why = ("sell" if had else "cash"), "期貨／費半明天要進場：先賣掉，錢留給期貨"
    elif busy_now:
        action, why = "cash", "期貨／費半持有中：不抱"
    elif want:
        action, why = ("hold" if had else "buy"), f"0050 在季線上（{cur['gap']:+.1f}%）"
    else:
        action, why = ("sell" if had else "cash"), f"0050 在季線下（{cur['gap']:+.1f}%）"
    near = None
    if cur["gap"] is not None and abs(cur["gap"]) < 2 and not busy_now:
        near = f"0050 離季線只有 {cur['gap']:+.1f}%，隨時可能{'跌破' if cur['above'] else '站上'}"
    return {"date": cur["d"], "want": want, "had": had, "action": action, "why": why, "near": near}


POST_DAYS = 2


def post_short(bars, pos, trades, pend):
    """外資轉空出場後放空 POST_DAYS 天。回傳 {status, entryDate, entry, coverDate, close} 或 None。
    status：pending＝明天開盤放空；hold＝持有中；cover＝明天開盤回補；done＝今天開盤已回補。"""
    D = [b["d"] for b in bars]
    last = len(bars) - 1
    if pos and any(p[0] == "exit" and "外資" in p[1] for p in pend):
        return {"status": "pending", "entryDate": None, "entry": None, "coverDate": None}
    t = next((t for t in reversed(trades) if "外資" in t.get("why", "")), None)
    if not t or t["exitDate"] not in D:
        return None
    x = D.index(t["exitDate"])
    c = x + POST_DAYS
    nxt = [D.index(u["entryDate"]) for u in trades if u["entryDate"] > t["exitDate"] and u["entryDate"] in D]
    if pos and pos["entryDate"] > t["exitDate"] and pos["entryDate"] in D:
        nxt.append(D.index(pos["entryDate"]))
    if nxt:
        c = min(c, min(nxt))
    early = any(p[0] == "enter" for p in pend) and not pos
    e = bars[x]["o"]
    base = {"entryDate": D[x], "entry": e, "close": bars[last]["c"], "pct": round((e - bars[last]["c"]) / e * 100, 2)}
    if last < c - 1:
        return {**base, "status": "cover" if early else "hold", "coverDate": None if not early else "next", "daysLeft": c - 1 - last}
    if last == c - 1:
        return {**base, "status": "cover", "coverDate": "next"}
    if last == c:
        return {**base, "status": "done", "coverDate": D[c], "exit": bars[c]["o"], "pct": round((e - bars[c]["o"]) / e * 100, 2)}
    return None


def tx_daily(data_dir):
    """台指日K：data/tx_1d.csv（滾動保存）或 data/hist/tx_1d.csv 起始，再用 tx_15m.csv 日盤蓋過最近的日子。"""
    p = os.path.join(data_dir, "tx_1d.csv")
    rows = {}
    for src in (os.path.join(data_dir, "hist", "tx_1d.csv"), p):
        if os.path.exists(src):
            for r in csv.DictReader(open(src, encoding="utf-8")):
                rows[r["time"]] = [float(r["open"]), float(r["high"]), float(r["low"]), float(r["close"])]
    for b in swing.daily_bars(os.path.join(data_dir, "tx_15m.csv")):
        rows[b["d"]] = [b["o"], b["h"], b["l"], b["c"]]
    keep = sorted(rows)[-KEEP:]
    with open(p, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["time", "open", "high", "low", "close"])
        for d in keep:
            w.writerow([d] + rows[d])
    return [{"d": d, "o": rows[d][0], "h": rows[d][1], "l": rows[d][2], "c": rows[d][3]} for d in keep]


def add_ma(bars, n=60):
    for i, b in enumerate(bars):
        b["ma"] = sum(x["c"] for x in bars[i - n + 1:i + 1]) / n if i >= n - 1 else None
    return bars


# ---------- 規則模擬 ----------
def simulate(bars, events, side, k0=2.0, trail=3.0, start=None):
    """events: {bar index: [(kind, why, signalDate)]}，kind=enter/exit，在該根開盤執行。
    side=+1 做多／−1 做空。回傳 (pos, trades, pending, lastEvents)。"""
    pos, trades = None, []
    s = bisect.bisect_left([b["d"] for b in bars], start or LIVE_START)
    for j in range(max(s, 1), len(bars)):
        b = bars[j]
        for kind, why, sd in events.get(j, []):
            if kind == "exit" and pos:
                trades.append(close(pos, b["d"], b["o"], why, side)); pos = None
        for kind, why, sd in events.get(j, []):
            if kind == "enter" and not pos and bars[j - 1]["atr"]:
                a = bars[j - 1]["atr"]; e = b["o"]
                pos = {"entryDate": b["d"], "entry": e, "atr0": round(a, 2), "stop": round(e - side * k0 * a, 2), "ext": e,
                       "why": why, "signalDate": sd}
        if pos:
            hit = b["l"] <= pos["stop"] if side > 0 else b["h"] >= pos["stop"]
            if hit:
                px = min(pos["stop"], b["o"]) if side > 0 else max(pos["stop"], b["o"])
                trades.append(close(pos, b["d"], px, "碰到停損", side)); pos = None
            elif b["atr"]:
                if side > 0:
                    pos["ext"] = max(pos["ext"], b["h"]); pos["stop"] = max(pos["stop"], round(pos["ext"] - trail * b["atr"], 2))
                else:
                    pos["ext"] = min(pos["ext"], b["l"]); pos["stop"] = min(pos["stop"], round(pos["ext"] + trail * b["atr"], 2))
    pend = events.get(len(bars), [])   # 下一根（還沒發生）要執行的
    return pos, trades, pend


def close(pos, d, px, why, side):
    pts = (px - pos["entry"]) * side
    return {"entryDate": pos["entryDate"], "entry": pos["entry"], "exitDate": d, "exit": round(px, 2), "pts": round(pts, 2),
            "pct": round(pts / pos["entry"] * 100, 2), "R": round(pts / (2 * pos["atr0"]), 2), "why": why, "entryWhy": pos["why"]}


def map_events(D, items, rule):
    """items: [(date_key, kind, why, signalDate)]，rule: 'after' = 第一根 date > key。"""
    ev = {}
    for key, kind, why, sd in items:
        j = bisect.bisect_right(D, key)
        ev.setdefault(j, []).append((kind, why, sd))
    return ev


def build(data_dir, offline=False):
    log = {}
    tx = add_ma(swing.add_atr(tx_daily(data_dir)))
    sox = update_sox(data_dir, offline, log)
    fj = json.load(open(os.path.join(data_dir, "foreign.json"), encoding="utf-8"))
    ZT = swing.z_by_date(fj)
    oj = opt_foreign.load_json(data_dir)
    ZO = opt_foreign.z_by_date(oj)
    net = update_cftc(data_dir, offline, log)
    ZU = retail_z(net)
    Dtx, Dsox = [b["d"] for b in tx], [b["d"] for b in sox]
    ft = lambda z: f"外資期貨 z {z:+.2f}"
    ut = lambda z: f"美國散戶 z {z:+.2f}"
    live = lambda d: d >= LIVE_START

    # 1 台指做多（外資期貨 z 或外資選擇權 z）
    it = [(d, "enter", ft(z) + " ≥ +1.5", d) for d, z in ZT.items() if z >= 1.5 and live(d)]
    txi = {b["d"]: b for b in tx}
    above = lambda d: d in txi and txi[d]["ma"] and txi[d]["c"] > txi[d]["ma"]
    it += [(d, "enter", f"外資選擇權 z {z:+.2f} ≥ +1.5 且台指在季線上", d) for d, z in ZO.items()
           if z >= 1.5 and live(d) and -1.5 < ZT.get(d, 0) < 1.5 and above(d)]
    it += [(d, "exit", ft(z) + " ≤ −1.5", d) for d, z in ZT.items() if z <= -1.5 and live(d)]
    txL = simulate(tx, map_events(Dtx, it, "after"), +1)
    # 2 費半兩倍做多（外資：下一個美股日；散戶：公布後第一個美股日）
    it = [(d, "enter", ft(z) + " ≥ +1.5", d) for d, z in ZT.items() if z >= 1.5 and live(d)]
    it += [(d, "exit", ft(z) + " ≤ −1.5", d) for d, z in ZT.items() if z <= -1.5 and live(d)]
    it += [(release(d), "enter", ut(z) + " ≤ −1.5（散戶大賣）", d) for d, z in ZU.items() if z <= -1.5 and live(release(d))]
    soxL = simulate(sox, map_events(Dsox, it, "after"), +1)
    # 3 台指做空：公布日（週五）台指收盤 < MA60
    it = []
    for d, z in ZU.items():
        r = release(d)
        if not live(r):
            continue
        if z >= 1.5:
            k = bisect.bisect_right(Dtx, r) - 1
            if k >= 0 and tx[k]["ma"] and tx[k]["c"] < tx[k]["ma"]:
                it.append((r, "enter", ut(z) + " ≥ +1.5（散戶大買）且台指在季線下", d))
        if z <= -1.5:
            it.append((r, "exit", ut(z) + " ≤ −1.5", d))
    it += [(d, "exit", ft(z) + " ≥ +1.5", d) for d, z in ZT.items() if z >= 1.5 and live(d)]
    txS = simulate(tx, map_events(Dtx, it, "after"), -1)

    zd = max(ZT) if ZT else None
    ud = max(ZU) if ZU else None
    es = etf_state(update_etf(data_dir, offline, log))
    ps = post_short(tx, *txL)
    tw_pend = any(p[0] == "enter" for p in txL[2] if not txL[0]) or any(p[0] == "enter" for p in txS[2] if not txS[0]) \
        or bool(ps and ps["status"] == "pending")
    ps_busy = ([({"entryDate": ps["entryDate"]}, [], [])] if ps and ps["status"] in ("hold", "cover") else [])
    us_pend = any(p[0] == "enter" for p in soxL[2] if not soxL[0])
    t, s = tx[-1], sox[-1]
    out = {
        "updated": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "liveStart": LIVE_START, "log": log,
        "tx": {"date": t["d"], "close": t["c"], "atr": round(t["atr"], 1), "ma60": round(t["ma"], 1)},
        "sox": {"date": s["d"], "close": s["c"], "atr": round(s["atr"], 2)},
        "foreign": {"date": zd, "z": round(ZT[zd], 2) if zd else None, "hist": [[d, round(ZT[d], 2)] for d in sorted(ZT)[-10:]]},
        "optForeign": {"date": oj.get("date"), "z": oj.get("z"), "net": oj.get("net"), "text": oj.get("text"),
                       "hist": [[d, round(ZO[d], 2)] for d in sorted(ZO)[-10:]]},
        "retail": {"report": ud, "release": release(ud) if ud else None, "z": round(ZU[ud], 2) if ud else None,
                   "hist": [[d, round(ZU[d], 2)] for d in sorted(ZU)[-8:]]},
        "systems": {},
        "etf": es and es[-1]["ma"] and {"date": es[-1]["d"], "close": round(es[-1]["c"], 2), "ma60": round(es[-1]["ma"] * es[-1]["c"] / es[-1]["a"], 2),
                                         "gap": round(es[-1]["gap"], 2), "above": es[-1]["above"]},
        "postShort": ps,
        "sleeves": {"tw": sleeve(es, [txL, txS] + ps_busy, tw_pend, t["d"]), "us": sleeve(es, [soxL], us_pend, s["d"])},
        "txBars": [[b["d"], b["h"], b["l"], b["c"], round(b["atr"], 1) if b["atr"] else None] for b in tx[-90:]],
    }
    for key, (pos, trades, pend), bars, side in (("txLong", txL, tx, 1), ("soxLong", soxL, sox, 1), ("txShort", txS, tx, -1)):
        out["systems"][key] = describe(key, pos, trades, pend, bars, side, out)
    return out


# 回測（2018/8～2026/12，台指做空 2011/6～）的最大累積回檔（R）與最長連虧：實戰追蹤的警戒線用
HIST = {"txLong": {"dd": 4.9, "streak": 6, "avgR": 0.69, "perYear": 7.3},
        "soxLong": {"dd": 4.35, "streak": 7, "avgR": 0.59, "perYear": 7.9},
        "txShort": {"dd": 1.37, "streak": 1, "avgR": 0.76, "perYear": 0.8}}
HALF_K, STOP_K, MIN_LINE, FAIL_N = 1.25, 1.6, (3.0, 4.0), 25


def track(key, pos, trades, bar, side):
    """實戰追蹤：從 LIVE_START 起照規則的累積 R（含持倉中未實現）、回檔、連虧與燈號。"""
    h = HIST[key]
    half = -max(MIN_LINE[0], round(HALF_K * h["dd"], 1))
    stop = -max(MIN_LINE[1], round(STOP_K * h["dd"], 1))
    cum = peak = dd = 0.0
    streak = maxst = 0
    for t in trades:
        cum += t["R"]; peak = max(peak, cum); dd = min(dd, cum - peak)
        streak = streak + 1 if t["R"] < 0 else 0
        maxst = max(maxst, streak)
    openR = round((bar["c"] - pos["entry"]) * side / (2 * pos["atr0"]), 2) if pos else 0.0
    now = cum + openR
    cur = now - max(peak, now)
    n = len(trades)
    avg = cum / n if n else None
    if n >= FAIL_N and avg is not None and avg <= 0:
        level, text = "fail", f"{n} 筆平均 {avg:+.2f}R ≤ 0：規則可能已失效，停止並重新檢查"
    elif cur <= stop:
        level, text = "stop", f"累積回檔 {cur:+.1f}R，超過暫停線 {stop}R：先暫停，重新檢查"
    elif cur <= half:
        level, text = "half", f"累積回檔 {cur:+.1f}R，超過警戒線 {half}R：部位減半"
    elif streak > max(h["streak"], 4):
        level, text = "half", f"連虧 {streak} 筆，超過回測最長 {max(h['streak'], 4)} 筆：部位減半"
    else:
        level, text = "ok", "正常，照規則做"
    return {"n": n, "wins": sum(1 for t in trades if t["R"] > 0), "cumR": round(cum, 2), "openR": openR, "nowR": round(now, 2),
            "ddR": round(cur, 2), "maxDD": round(min(dd, cur), 2), "streak": streak, "maxStreak": maxst,
            "avgR": round(avg, 2) if avg is not None else None, "halfLine": half, "stopLine": stop, "level": level, "text": text,
            "hist": h}


def describe(key, pos, trades, pend, bars, side, o):
    b = bars[-1]
    zt, zu = o["foreign"]["z"], o["retail"]["z"]
    enter = next((p for p in pend if p[0] == "enter"), None) if not pos else None
    exit_ = next((p for p in pend if p[0] == "exit"), None) if pos else None
    near = []
    if pos:
        dist = (b["c"] - pos["stop"]) * side
        if b["atr"] and dist < 0.5 * b["atr"]:
            near.append(f"收盤離停損只剩 {dist:,.0f} 點（不到 0.5 ATR）")
        if key != "txShort" and zt is not None and -1.5 < zt <= -NEAR:
            near.append(f"外資 z {zt:+.2f}，接近出場線 −1.5")
        if key == "txShort" and zt is not None and NEAR <= zt < 1.5:
            near.append(f"外資 z {zt:+.2f}，接近回補線 +1.5")
    else:
        if key in ("txLong", "soxLong") and zt is not None and NEAR <= zt < 1.5:
            near.append(f"外資 z {zt:+.2f}，接近進場線 +1.5")
        zo = (o.get("optForeign") or {}).get("z")
        if key == "txLong" and zo is not None and zo >= NEAR:
            up = b["ma"] and b["c"] > b["ma"]
            if zo < 1.5 and up:
                near.append(f"外資選擇權 z {zo:+.2f}，接近進場線 +1.5（台指在季線上）")
            elif zo >= 1.5 and not up and b["ma"]:
                near.append(f"外資選擇權 z {zo:+.2f} 已達標，但台指在季線下 {b['ma'] - b['c']:,.0f} 點；站回季線才算")
        if key == "soxLong" and zu is not None and -1.5 < zu <= -NEAR:
            near.append(f"美國散戶 z {zu:+.2f}，接近進場線 −1.5（下次 CFTC 報告週五公布）")
        if key == "txShort" and zu is not None:
            below = b["ma"] and b["c"] < b["ma"]
            if NEAR <= zu < 1.5 and below:
                near.append(f"美國散戶 z {zu:+.2f}、台指在季線下，接近做空條件（z ≥ +1.5）")
            elif zu >= 1.5 and not below and b["ma"]:
                near.append(f"美國散戶 z {zu:+.2f} 已達標，但台指在季線上 {b['c'] - b['ma']:,.0f} 點；跌破季線才算")
    status = "exit" if exit_ else "hold" if pos else "enter" if enter else "near" if near else "flat"
    return {"status": status, "pos": pos, "pending": (enter or exit_) and {"action": (enter or exit_)[0], "why": (enter or exit_)[1],
            "signalDate": (enter or exit_)[2]}, "near": near, "trades": trades[-10:],
            "lastClosed": trades[-1] if trades and trades[-1]["exitDate"] == b["d"] else None,
            "track": track(key, pos, trades, b, side)}


NAMES = {"txLong": "台指做多", "soxLong": "費半兩倍做多", "txShort": "台指做空"}
WHEN = {"txLong": "明天日盤 08:45 開盤", "soxLong": "下一個美股交易日開盤（台北晚上）", "txShort": "下一個日盤 08:45 開盤"}


def notify(out, data_dir):
    """費半與做空的進出場推播（台指做多由 swing.py 推）。"""
    sp = os.path.join(data_dir, "signals_state.json")
    st = json.load(open(sp, encoding="utf-8")) if os.path.exists(sp) else {}
    for key in ("soxLong", "txShort"):
        s = out["systems"][key]
        msg = None
        if s["pending"]:
            act = "進場" if s["pending"]["action"] == "enter" else "出場"
            msg = (f"{NAMES[key]}｜{WHEN[key]}{act}", s["pending"]["why"])
        elif s["lastClosed"]:
            c = s["lastClosed"]; msg = (f"{NAMES[key]}｜已出場（{c['why']}）", f"{c['entryDate']} → {c['exitDate']}：{c['pct']:+.1f}%，{c['R']:+.2f}R")
        if msg:
            k = f"{key}|{msg[0]}|{(s['pending'] or {}).get('signalDate') or (s['lastClosed'] or {}).get('exitDate')}"
            if st.get(key) != k:
                ok, r = swing.send(msg[0], msg[1], 4)
                out.setdefault("push", {})[key] = r
                if ok:
                    st[key] = k
    ps = out.get("postShort")
    if ps and ps["status"] in ("pending", "cover"):
        msg = ("台指｜明天 08:45 開盤放空 2 天", "外資轉空：多單出場的同一個開盤放空（微台；資金不夠用 00632R），第 2 天後開盤回補") \
            if ps["status"] == "pending" else ("台指｜明天 08:45 開盤回補空單", f"外資轉空後的 2 天放空到期（{ps['entryDate']} 進場 {ps['entry']:,.0f}）")
        k = f"post|{ps['status']}|{out['tx']['date']}"
        if st.get("post") != k:
            ok, r = swing.send(msg[0], msg[1], 4)
            out.setdefault("push", {})["post"] = r
            if ok:
                st["post"] = k
    for key, (name, when, what) in {"tw": ("台灣帳戶 0050", "明天開盤", "0050"), "us": ("美國帳戶 EWT", "今晚美股開盤", "EWT")}.items():
        sl = (out.get("sleeves") or {}).get(key)
        if sl and sl["action"] in ("buy", "sell"):
            k = f"etf_{key}|{sl['action']}|{sl['date']}"
            if st.get("etf_" + key) != k:
                ok, r = swing.send(f"{name}｜{when}{'買進' if sl['action'] == 'buy' else '賣出'} {what}", sl["why"], 3)
                out.setdefault("push", {})["etf_" + key] = r
                if ok:
                    st["etf_" + key] = k
    json.dump(st, open(sp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    d = os.path.join(ROOT, "data")
    if "--data" in sys.argv:
        d = sys.argv[sys.argv.index("--data") + 1]
    o = build(d, offline="--offline" in sys.argv)
    notify(o, d)
    json.dump(o, open(os.path.join(d, "signals.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for k, s in o["systems"].items():
        print(NAMES[k], s["status"], s["pending"], s["near"], s["pos"] and s["pos"]["stop"])
    print("0050", o["etf"], o["sleeves"], "放空2天", o["postShort"])
    print("外資", o["foreign"]["date"], o["foreign"]["z"], "散戶", o["retail"], o["log"])
