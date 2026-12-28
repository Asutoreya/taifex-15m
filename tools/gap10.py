"""空手時的當沖單：早盤跳空、10 點確認（2026/12/28 起；使用者 12/24 同意加進規則）。

規則（研究：research 分支 research/swing_2026_12/flat_tech/，README「空手時用技術面做台指期」）：
1. 規則手上沒有台指部位的日子才做（抱 0050 也算空手）。昨天留著的單今天盤中才碰停損，今天不算空手。
2. 08:45 開盤價和夜盤 05:00 收盤價（同一個合約）差超過 0.2 × ATR20（前一個交易日的日K ATR）。
3. 10:00 的價格還在開盤價的同一側（往上跳空要高於開盤、往下要低於開盤）→ 順著跳空方向進場。
4. 停損 0.75 ATR、停利 1.5 ATR，都沒碰到就 13:44 平倉（結算日 13:29），不留倉。
5. 口數看波動（2026/12/29 起，使用者 12/28 同意；以前一律 2%）：進場前最後一個收盤的 ATR20 ÷ 收盤價 ≥ 1.5%（VOL_K）→ 停損一次最多賠本金 3%（RISK_HI），
   否則 1.5%（RISK_LO）。夜盤單也一樣。1 口都不夠時停損縮到 0.5 ATR 再算；還是不夠就不做。
   低波動時走不遠、成本佔比高，那幾年容易小賠；兩招合起來平均每筆還是約 2%。研究：research/flat_vol_2026_12/README.md。
6. 停用線：累計損益從高點回落 5 ATR（STOP_DD）→ 停止推播、重新檢查；之後帳面漲回來也不會自己恢復（要恢復就把 START 改成檢查完那天）。
7. 合計停用線（2026/12/25 使用者同意加）：這一招和夜盤單（night.py）的實戰損益合在一起，從高點賠掉帳戶 15%（BOTH_LINE）→ 兩招都停。
   照自己的資金、每筆該做的口數算（both()）；停用後一樣不會自己恢復，檢查完把 gap10.START 或 night.START 改掉才會再推。
   （下面這些模擬是一律 2% 時算的；口數看波動後 360 筆最多賠 5～6%，優勢剩一半時 5 年內誤停的機率和 2% 一樣約 16%。）
   研究：分支 claude/stoic-hawking-4n6020 的 research/flat2_2026_12/own/kill3.py。以 40 萬、現在的波動算，兩招都失效時，只有各自 5 ATR 要賠到帳戶約 33～38% 才全部停，
   加上合計線約 16～17% 就停；2015/6～2026/12 的 360 筆照順序跑，最多賠 7～11%，不會誤停；優勢還在時 5 年內誤停約 2～9%。

用法：
  python tools/gap10.py entry [--dry]   09:56 由 clock.yml 觸發；等到 10:00 過幾秒再抓價，有訊號就推播，寫 data/gap10.json
  python tools/gap10.py exit  [--dry]   13:37 觸發（結算日 13:22）：今天有做的話，提醒平倉；再等到收盤，用 1 分K 記下照規則的結果（data/gap10_log.csv）
  history()／section()                  signals.py 收盤後重算成績，放進 signals.json 的 gap10：有 1 分K 紀錄的用紀錄（13:44 的價格），沒有就用 tx_15m.csv 估（13:45 收盤價）
抓不到資料、時間太晚（10:20 以後）、signals.json 不是前一個交易日的 → 不推播，原因寫進 data/gap10.json。
data/gap10.json、gap10_log.csv 是公開的：不寫資金和口數。測試：python tests/test_gap10.py
"""
import json
import math
import os
import sys
import time
from datetime import date, datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mktdays  # noqa: E402
import swing  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TPE = timezone(timedelta(hours=8))
START = "2026-12-28"                 # 實戰成績從這天起算
GAP_K, SL_K, SL_SMALL, TP_K = 0.2, 0.75, 0.5, 1.5
VOL_K, RISK_HI, RISK_LO = 0.015, 0.03, 0.015   # ATR20÷收盤 ≥ VOL_K → 停損一次最多賠本金 RISK_HI，否則 RISK_LO
RISK_OLD, RISK_FROM = 0.02, "2026-12-29"      # 這天以前進場的單照舊規則一律 2%（合計停用線、平倉提醒要用當時的口數）
STOP_DD, COST = 5.0, 0.00025
BOTH_LINE = 0.15                     # 早盤跳空單＋夜盤單合計從高點賠掉帳戶的幾 % 就兩招都停
T_ENTRY, T_LATE = (10, 0), (10, 20)  # 10:20 以後不追（回測晚 15 分鐘內成績差不多）


# ---------- 日期 ----------
def prev_day(d):
    x = date.fromisoformat(d) - timedelta(days=1)
    while not mktdays.is_open(x.isoformat()):
        x -= timedelta(days=1)
    return x.isoformat()


def settle_day(d):
    """d 是不是台指期結算日（每月第三個週三；碰到休市就順延到下一個交易日）。"""
    y, m = int(d[:4]), int(d[5:7])
    x = date(y, m, 1)
    x += timedelta(days=(2 - x.weekday()) % 7 + 14)
    while not mktdays.is_open(x.isoformat()):
        x += timedelta(days=1)
    return x.isoformat() == d


# ---------- 規則 ----------
def busy_today(sig):
    """signals.json（前一個交易日收盤後）→ 今天日盤規則手上有沒有台指部位。回傳原因文字，空手就是空字串。"""
    s = sig.get("systems") or {}
    L, H, P = s.get("txLong") or {}, s.get("txShort") or {}, sig.get("postShort") or {}
    act = lambda x: (x.get("pending") or {}).get("action")
    if act(L) == "enter":
        return "規則今天 08:45 進場做多"
    if P.get("status") in ("pending", "hold"):
        return "規則今天有外資轉空後的空單"
    if L.get("pos") and act(L) != "exit":
        return "規則抱著台指多單"
    if act(H) == "enter":
        return "規則今天 08:45 進場放空"
    if H.get("pos") and act(H) != "exit":
        return "規則抱著台指空單"
    return ""


def levels(ref, atr):
    """今天要看的價位：開盤要在 up 以上或 dn 以下才算跳空；停損、停利的點數。"""
    r = lambda k: int(round(k * atr))
    return {"thr": r(GAP_K), "up": int(math.floor(ref + GAP_K * atr)) + 1 if ref else None, "dn": int(math.ceil(ref - GAP_K * atr)) - 1 if ref else None,
            "sl": r(SL_K), "slS": r(SL_SMALL), "tp": r(TP_K)}


def judge(ref, o, p10, atr):
    """回傳 (方向 1／-1／0, 原因)。方向＝跳空方向；0＝今天不做。"""
    g = o - ref
    if abs(g) <= GAP_K * atr:
        return 0, "跳空不夠大"
    d = 1 if g > 0 else -1
    if (p10 - o) * d <= 0:
        return 0, "10 點已經被拉回開盤價"
    return d, ""


def risk_of(atr, close, day=RISK_FROM):
    """停損一次最多賠本金的比例。atr、close＝進場前最後一個日盤收盤的數字；day＝進場那天（RISK_FROM 以前是舊規則）。沒有收盤價就用小的。"""
    if day < RISK_FROM:
        return RISK_OLD
    return RISK_HI if atr and close and atr / close >= VOL_K else RISK_LO


def size(capital, atr, risk):
    """(口數, 停損倍數)。停損一次最多賠本金 risk（risk_of()）；1 口都不夠就把停損縮到 0.5 ATR；還不夠回傳 (0, SL_SMALL)。"""
    for k in (SL_K, SL_SMALL):
        q = int(capital * risk / (k * atr * swing.MULT) + 1e-9)
        if q >= 1:
            return q, k
    return 0, SL_SMALL


def stats(trades, start=START, key="r"):
    """實戰成績（ATR 單位，已扣成本）：只算 start 以後的單。key="rS"＝停損 0.5 ATR 那個版本（資金小的帳戶做的）。
    stop：曾經從高點掉 STOP_DD 就一直是停用（以前只看現在的回檔，漲回來會不聲不響又開始推，2026/12/25 修正）。"""
    cum = peak = dd = mdd = 0.0
    n = w = 0
    for t in trades:
        if t["d"] < start:
            continue
        r = t.get(key, t["r"])
        n += 1; w += r > 0
        cum += r; peak = max(peak, cum); dd = cum - peak; mdd = min(mdd, dd)
    return {"n": n, "wins": w, "cum": round(cum, 2), "dd": round(dd, 2), "maxDD": round(mdd, 2), "line": -STOP_DD, "stop": mdd <= -STOP_DD}


def mine(sec, capital, atr, close):
    """signals.json 的 gap10／night → 這個帳戶真正在做的那個版本（停損 0.75 或 0.5 ATR）的成績。"""
    sec = sec or {}
    return (sec.get("statsS") if atr and size(capital, atr, risk_of(atr, close))[1] == SL_SMALL else None) or sec.get("stats") or {}


def live_rows(trades, start=START):
    """實戰的單縮成 [日期, 當時的 ATR, r, rS, 停損一次賠本金的比例]，給合計停用線用（signals.json 的 gap10.live、night.live；頁面也用這個算）。"""
    return [[t["d"], round(t["atr"], 1), t["r"], t.get("rS", t["r"]), t.get("risk", RISK_OLD)] for t in trades if t["d"] >= start]


def both(sig, capital):
    """兩招合計的停用線。sig：signals.json（gap10.live、night.live）。照這個資金每筆該做的口數，把實戰的單依平倉先後排在一起，
    換成帳戶的比例，看從高點賠了多少。已經各自碰到 5 ATR 停用線的那一招，之後沒在做，就不再算進來。
    每次都用現在的資金重算，所以公開的檔案不用寫資金、口數和賠了幾 %。回傳 {n, cum, dd, maxDD, stop}（0.15＝帳戶的 15%）。"""
    atr, close = (sig.get("tx") or {}).get("atr"), (sig.get("tx") or {}).get("close")
    small = atr and size(capital, atr, risk_of(atr, close))[1] == SL_SMALL                 # 各自的停用線看哪個版本：同 mine()
    rows = sorted([x[0], i, x[1], x[2], x[3], x[4] if len(x) > 4 else RISK_OLD] for i, k in enumerate(("gap10", "night")) for x in (sig.get(k) or {}).get("live") or [])
    off, c1, p1 = [False, False], [0.0, 0.0], [0.0, 0.0]
    cum = peak = dd = mdd = 0.0
    n = 0
    for _, i, a, r, rs, risk in rows:                                       # 同一天：早盤單 13:44 平倉在前，夜盤單隔天 08:45 平倉在後
        if off[i]:
            continue
        q, s = size(capital, a, risk)
        if q:
            n += 1
            cum += (rs if s == SL_SMALL else r) * a * swing.MULT * q / capital
            peak = max(peak, cum); dd = cum - peak; mdd = min(mdd, dd)
        c1[i] += rs if small else r
        p1[i] = max(p1[i], c1[i])
        off[i] = c1[i] - p1[i] <= -STOP_DD
    return {"n": n, "cum": round(cum, 4), "dd": round(dd, 4), "maxDD": round(mdd, 4), "stop": mdd <= -BOTH_LINE + 1e-9}


def both_key():
    """合計停用的記號（signals_state.json 的 flat2）：兩招的 START。改了其中一個 START，舊的記號就失效、重新算。
    用程式裡的常數，不用 signals.json 的 start：哪天其中一段算失敗（gap10＝null）也不會變成自己恢復。"""
    import night
    return f"{START}|{night.START}"


def both_off(data_dir, sig, capital):
    """兩招是不是因為合計停用線停著：以前碰到過（資金改了也不會自己恢復），或照現在的資金重算碰到了。"""
    st = read_json(os.path.join(data_dir, "signals_state.json"), {}) or {}
    return st.get("flat2") == both_key() or both(sig, capital)["stop"]


BOTH_WHY = f"早盤跳空單和夜盤單合計從高點賠掉超過帳戶的 {BOTH_LINE * 100:.0f}%，兩招都停用"


# ---------- 用 15 分K 重算每一天（收盤後） ----------
def day_rows(rows):
    """tx_15m.csv 的列 → {交易日: {day: [K…], ref: 前一段夜盤最後一根}}。K＝(時間, 開, 高, 低, 收, 合約)。"""
    out, night = {}, None
    for r in rows:
        k = (r["time"], float(r["open"]), float(r["high"]), float(r["low"]), float(r["close"]), r.get("contract"))
        if r.get("session") == "night":
            night = k
        else:
            d = r["time"][:10]
            if d not in out:
                out[d] = {"day": [], "ref": night}
                night = None
            out[d]["day"].append(k)
    return out


def replay(bars, d, sl, tp, last="13:30"):
    """bars：當天 10:00 起的 15 分K；d 方向；sl／tp 點數。先碰停損算停損；開盤就跳過停損用開盤價。回傳 (出場價, 原因)。"""
    e = bars[0][1]
    st, tg = e - d * sl, e + d * tp
    for i, b in enumerate(bars):
        if b[0][11:16] > last:
            break
        if i and (b[1] - st) * d <= 0:
            return b[1], "停損"
        if i and (b[1] - tg) * d > 0:
            return b[1], "停利"
        lo, hi = (b[3], b[2]) if d > 0 else (b[2], b[3])
        if (lo - st) * d <= 0:
            return st, "停損"
        if (hi - tg) * d > 0:
            return tg, "停利"
        x = b[4]
    return x, "13:44"


def result(e, x, d, a):
    """(點數, ATR 單位、扣掉來回成本的損益)。"""
    return round((x - e) * d), round(((x / e - 1) * d - COST) * e / a, 3)


def history(rows, tx, busy, log=None):
    """每個交易日照規則做一次（舊到新）。tx：日K（有 atr）；busy(日期)＝那天日盤規則有沒有部位；log＝load_log() 的 1 分K 紀錄。
    r／exit／how＝停損 0.75 ATR；rS／exitS／howS＝資金小、停損 0.5 ATR 的版本。"""
    atr, pc = {}, {}
    for a, b in zip(tx, tx[1:]):
        atr[b["d"]], pc[b["d"]] = a.get("atr"), a.get("c")
    out = []
    for d, v in sorted(day_rows(rows).items()):
        B, ref, a = v["day"], v["ref"], atr.get(d)
        m = {b[0][11:16]: b for b in B}
        if not a or not ref or "08:45" not in m or "09:45" not in m or "10:00" not in m or ref[5] != m["08:45"][5]:
            continue
        o, p10 = m["08:45"][1], m["09:45"][4]
        dr, why = judge(ref[4], o, p10, a)
        row = {"d": d, "ref": ref[4], "open": o, "p10": p10, "gap": round(o - ref[4]), "thr": round(GAP_K * a), "atr": round(a, 1), "risk": risk_of(round(a, 1), pc.get(d), d), "dir": dr, "why": why}
        if busy(d):
            row.update(dir=0, why="規則有部位", busy=True)
        elif dr:
            after = [b for b in B if b[0][11:16] >= "10:00"]
            settle = settle_day(d)
            if after[-1][0][11:16] < ("13:15" if settle else "13:30"):
                continue                      # 今天還沒收盤：等收盤後再算成績
            e, end = after[0][1], "13:29" if settle else "13:44"
            g = (log or {}).get(d)
            if g and g["dir"] == dr:
                e = g["entry"]
            row["entry"] = e
            for k, sfx in ((SL_K, ""), (SL_SMALL, "S")):
                if g and g["dir"] == dr:
                    x, how = g["exit" + sfx], g["how" + sfx]
                else:
                    x, how = replay(after, dr, k * a, TP_K * a, "13:15" if settle else "13:30")
                    how = end if how == "13:44" else how
                pts, r = result(e, x, dr, a)
                row.update({"exit" + sfx: round(x), "how" + sfx: how, "pts" + sfx: pts, "r" + sfx: r})
        out.append(row)
    return out


def section(data_dir, tx, busy, out):
    """signals.json 的 gap10。out：signals.py 這次的輸出（要有 tx、systems、postShort）。"""
    import csv
    rows = list(csv.DictReader(open(os.path.join(data_dir, "tx_15m.csv"), encoding="utf-8")))
    H = history(rows, tx, busy, load_log(data_dir))
    T = [h for h in H if h["dir"]]
    nxt = mktdays.next_day(out["tx"]["date"])
    ref = day_ref(rows, out["tx"]["date"])
    a, c = out["tx"]["atr"], out["tx"].get("close")
    why = busy_today(out)
    last = H[-1] if H else None
    chk = read_json(os.path.join(data_dir, "gap10.json"), {}) or {}
    keep = lambda h: {k: h[k] for k in ("d", "dir", "gap", "thr", "open", "ref", "p10", "entry", "exit", "how", "pts", "r", "exitS", "howS", "ptsS", "rS") if k in h}
    return {"start": START, "k": {"gap": GAP_K, "sl": SL_K, "slS": SL_SMALL, "tp": TP_K, "risk": risk_of(a, c, nxt), "vol": VOL_K, "riskHi": RISK_HI, "riskLo": RISK_LO, "mult": swing.MULT, "both": BOTH_LINE},
            "next": {"date": nxt, "busy": why, "ref": ref, "settle": settle_day(nxt), "atr": a, **levels(ref, a)},
            "last": last and {**keep(last), "why": last["why"]}, "trades": [keep(t) for t in T[-8:]], "stats": stats(T), "statsS": stats(T, key="rS"), "live": live_rows(T),
            "push": {k: chk[k] for k in ("date", "status", "why", "at", "exitAt") if k in chk} or None}


def day_ref(rows, last_day):
    """最後一個日盤之後那段夜盤的收盤價（05:00）；還沒走完（清晨 05:00 前、晚上更新時）就回傳 None。"""
    if not rows or rows[-1].get("session") != "night" or rows[-1]["time"][11:16] != "04:45" or rows[-1]["time"][:10] <= last_day:
        return None
    return float(rows[-1]["close"])


LOG = ["date", "dir", "entry", "exit", "how", "exitS", "howS"]


def load_log(data_dir):
    import csv
    p = os.path.join(data_dir, "gap10_log.csv")
    if not os.path.exists(p):
        return {}
    return {r["date"]: {"dir": int(r["dir"]), "entry": float(r["entry"]), "exit": float(r["exit"]), "how": r["how"], "exitS": float(r["exitS"]), "howS": r["howS"]}
            for r in csv.DictReader(open(p, encoding="utf-8"))}


def save_log(data_dir, day, g):
    import csv
    L = load_log(data_dir)
    L[day] = g
    with open(os.path.join(data_dir, "gap10_log.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(LOG)
        for d in sorted(L):
            w.writerow([d] + [L[d][k] for k in LOG[1:]])


# ---------- 盤中 ----------
def read_json(p, default=None):
    try:
        return json.load(open(p, encoding="utf-8"))
    except Exception:  # noqa
        return default


def fetch_day():
    """期交所行情資訊網的當天日盤 1 分K：{sym, contract, cdate, ticks: [(分鐘結束 'HH:MM', 開, 高, 低, 收)]}。"""
    sys.path.insert(0, ROOT)
    import intraday
    try:
        sym = intraday.near_symbol("0")
        return parse(intraday.post("getChartData1M", {"SymbolID": sym}), sym, intraday.contract_of)
    except Exception as e:  # noqa  行情資訊網抓不到（2026/12/25 起要求真人驗證）→ 備援
        print("行情資訊網抓不到，改用備援", repr(e)[:120])
        import txalt
        return txalt.live("day")


def parse(d, sym, contract_of=None):
    cd = (d.get("Quote") or {}).get("CDate") or ""
    fld = d.get("Field") or ["T", "O", "H", "L", "C", "V"]
    ix = {k: fld.index(k) for k in "TOHLC"}
    tk = []
    for t in d.get("Ticks") or []:
        try:
            T = str(t[ix["T"]]).zfill(6)
            v = [float(t[ix[k]]) for k in "OHLC"]
        except (ValueError, IndexError, TypeError):
            continue
        if v[3] > 0:
            tk.append((f"{T[:2]}:{T[2:4]}", *v))
    return {"sym": sym, "contract": contract_of(sym, cd or "20000101") if contract_of else "", "cdate": f"{cd[:4]}-{cd[4:6]}-{cd[6:8]}" if len(cd) == 8 else "",
            "ticks": sorted(tk)}


def night_ref(data_dir, day, contract, fetch=None):
    """夜盤 05:00 收盤價：先看 tx_15m.csv（清晨的更新已經放進去），沒有就抓行情資訊網的夜盤。"""
    import csv
    p = os.path.join(data_dir, "tx_15m.csv")
    if os.path.exists(p):
        rows = [r for r in csv.DictReader(open(p, encoding="utf-8")) if r["time"][:10] <= day]
        x = day_ref(rows, prev_day(day))
        if x and (not contract or rows[-1].get("contract") == contract):
            return x, "tx_15m"
    try:
        s = (fetch or _night)()
        if s and s["bars"] and s["bars"][-1][0].strftime("%H:%M") == "04:45" and (not contract or s["contract"] == contract) \
                and s["bars"][-1][0].strftime("%Y-%m-%d") > prev_day(day):
            return s["bars"][-1][4], "mis"
    except Exception as e:  # noqa
        print("夜盤抓取失敗", repr(e)[:200])
    return None, ""


def _night():
    sys.path.insert(0, ROOT)
    import intraday
    try:
        return intraday.get_session("1", "night")
    except Exception as e:  # noqa
        print("行情資訊網抓不到，改用備援", repr(e)[:120])
        import txalt
        return txalt.night_15m()


def f0(x):
    return f"{x:,.0f}"


def risk_text(c):
    """推播最後一行：這次停損一次最多賠幾 %、為什麼。"""
    why = {RISK_HI: f"波動大，ATR 是指數的 {VOL_K * 100:g}% 以上", RISK_LO: f"波動小，ATR 不到指數的 {VOL_K * 100:g}%"}.get(c["risk"])
    return f"停損一次最多賠 {c['risk'] * 100:g}%" + (f"：{why}" if why else "")


def entry_msg(c, capital):
    """進場推播（標題, 內文）；資金不夠 1 口時也推，講清楚今天不做。"""
    d, a = c["dir"], c["atr"]
    q, k = size(capital, a, c["risk"])
    e, sl, tp = c["entry"], k * a, TP_K * a
    act = "做多" if d > 0 else "放空"
    end = "13:29" if c.get("settle") else "13:44"
    a1 = (f"夜盤 05:00 收 {f0(c['ref'])}，08:45 開 {f0(c['open'])}（跳空 {c['open'] - c['ref']:+,.0f} 點，門檻 {f0(GAP_K * a)}）；"
          f"10:00 在 {f0(c['p10'])}，還在開盤價{'上' if d > 0 else '下'}面")
    if not q:
        return f"台指｜跳空單有訊號（{act}），但資金不夠", "\n".join(
            [a1, f"1 口微台就算停損縮到 {SL_SMALL:g} ATR 也要賠約 {f0(SL_SMALL * a * swing.MULT)} 元，超過本金 {c['risk'] * 100:g}%：今天不做",
             f"（資金以 {capital / 10000:,.0f} 萬算）"])
    return f"台指｜空手日跳空單：現在{act}微台 {q} 口", "\n".join(
        [a1, f"參考價 {f0(e)}；10:20 以後就不要追",
         f"停損 {f0(e - d * sl)}（{k:g} ATR，{f0(sl)} 點，{q} 口約賠 {f0(sl * swing.MULT * q)} 元）",
         f"停利 {f0(e + d * tp)}（{TP_K:g} ATR，很少碰到）。停損、停利一張成交，另一張馬上取消",
         f"都沒碰到：{end} 前平倉，不留倉。13:40 左右會再提醒" if not c.get("settle") else f"都沒碰到：{end} 前平倉（今天結算），不留倉。13:25 左右會再提醒",
         f"（資金以 {capital / 10000:,.0f} 萬算，{risk_text(c)}）"])


def run_entry(data_dir, now=None, fetch=fetch_day, wait=True, dry=False, sleep=time.sleep):
    """回傳寫進 data/gap10.json 的內容。"""
    clock = now if callable(now) else (lambda: now) if now else (lambda: datetime.now(TPE).replace(tzinfo=None))
    t = clock()
    day = t.strftime("%Y-%m-%d")
    p = os.path.join(data_dir, "gap10.json")
    old = read_json(p, {}) or {}
    c = {"date": day, "status": "", "dir": 0, "why": ""}
    if old.get("date") == day and old.get("warned"):
        c["warned"] = True                      # 「自己看」已經推過，同一天不再推

    def done(status, why="", **k):
        c.update(status=status, why=why, at=clock().strftime("%H:%M"), **k)
        if not dry:
            json.dump(c, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(status, why, json.dumps(c, ensure_ascii=False))
        return c

    if not mktdays.is_open(day):
        print("今天休市"); return None
    if old.get("date") == day and old.get("status") in ("signal", "none", "busy", "paused"):
        print("今天檢查過了", old["status"]); return old
    sig = read_json(os.path.join(data_dir, "signals.json"), {}) or {}
    tx = sig.get("tx") or {}
    if tx.get("date") != prev_day(day):
        return done("nodata", f"規則資料停在 {tx.get('date')}，不是前一個交易日 {prev_day(day)}")
    why = busy_today(sig)
    if why:
        return done("busy", why)
    c["risk"] = risk_of(tx.get("atr"), tx.get("close"), day)      # 記下來：平倉提醒用同一個口數
    import signals
    capital = 400000 if dry else swing.capital_now()      # 試跑會把內容印在公開的 Actions 紀錄：用預設金額，不用真的資金
    if mine(sig.get("gap10"), capital, tx.get("atr"), tx.get("close")).get("stop"):
        return done("paused", f"累計損益從高點回落超過 {STOP_DD:g} ATR，已停用")
    if both_off(data_dir, sig, capital):
        return done("paused", BOTH_WHY)
    if signals.paused(data_dir, capital):
        return done("paused", "規則帳戶掉超過 35%，現在是暫停")
    while wait and clock() < t.replace(hour=T_ENTRY[0], minute=T_ENTRY[1], second=8, microsecond=0):
        sleep(3)
    m, err = None, ""
    for i in range(6):
        try:
            m = fetch()
            if m["cdate"] == day and m["ticks"] and m["ticks"][-1][0] >= "10:00":
                break
            err = f"行情還沒到 10:00（日期 {m['cdate']}，最後 {m['ticks'][-1][0] if m['ticks'] else '沒有'}）"
        except Exception as e:  # noqa
            err = repr(e)[:150]
        m = None
        if clock() >= t.replace(hour=T_LATE[0], minute=T_LATE[1]):
            break
        sleep(10)
    if not m:
        return blind(done, clock, c, sig, data_dir, day, err, dry)
    if clock() >= t.replace(hour=T_LATE[0], minute=T_LATE[1], second=0):
        late = True
    else:
        late = False
    before = [x for x in m["ticks"] if x[0] <= "10:00"]
    if not before or before[0][0] > "08:47":
        return blind(done, clock, c, sig, data_dir, day, "沒有 08:45 開盤那一分鐘的價格", dry)
    after = [x for x in m["ticks"] if x[0] > "10:00"]
    a = float(tx["atr"])
    ref, src = night_ref(data_dir, day, m["contract"])
    if ref is None:
        return blind(done, clock, c, sig, data_dir, day, "抓不到夜盤 05:00 收盤價", dry)
    o, p10 = before[0][1], before[-1][4]
    dr, why = judge(ref, o, p10, a)
    c.update(ref=ref, open=o, p10=p10, gap=round(o - ref), thr=round(GAP_K * a), atr=a, contract=m["contract"], refSrc=src, settle=settle_day(day))
    if not dr:
        return done("none", why)
    c.update(dir=dr, entry=after[0][1] if after else p10)
    if late:
        return done("late", "檢查得太晚（過了 10:20），不追", dir=dr)
    msg = entry_msg(c, capital)
    if dry:
        print(msg[0] + "\n" + msg[1]); return done("signal")
    ok, r = swing.send(msg[0], msg[1], 5)
    if not ok and os.environ.get("NTFY_TOPIC") and os.environ.get("SWING_LIVE") == "1":
        sleep(5); ok, r = swing.send(msg[0], msg[1], 5)
    return done("signal", push=r)


def walk(ticks, d, e, sl, tp, end):
    """10:00 以後逐分鐘走：回傳 (出場價, 原因, 時間)；還沒到 end 也沒碰到＝(最後價, None, 時間)。"""
    st, tg, x, t = e - d * sl, e + d * tp, e, "10:00"
    for i, k in enumerate(k for k in ticks if k[0] > "10:00"):
        if k[0] > end:
            break
        if i and (k[1] - st) * d <= 0:
            return k[1], "停損", k[0]
        if i and (k[1] - tg) * d > 0:
            return k[1], "停利", k[0]
        lo, hi = (k[3], k[2]) if d > 0 else (k[2], k[3])
        if (lo - st) * d <= 0:
            return st, "停損", k[0]
        if (hi - tg) * d > 0:
            return tg, "停利", k[0]
        x, t = k[4], k[0]
    return x, None, t


def blind(done, clock, c, sig, data_dir, day, err, dry):
    """空手的日子抓不到行情：第二次（10:03 那輪）還是不行就推一則，請使用者自己看。一天只推一次；資金不夠 1 口就不推。"""
    t = clock()
    if (10, 2) <= (t.hour, t.minute) < T_LATE and not dry and not c.get("warned"):
        a = float(sig["tx"]["atr"])
        q, k = size(swing.capital_now(), a, c["risk"])
        ref = night_ref(data_dir, day, None, fetch=lambda: None)[0]
        L, st = levels(ref, a), settle_day(day)
        how = f"08:45 開盤在 {f0(L['up'])} 以上或 {f0(L['dn'])} 以下" if ref else f"08:45 開盤和夜盤 05:00 收盤差超過 {f0(L['thr'])} 點"
        if q:
            c["warned"] = swing.send("台指｜跳空單今天要自己看", "\n".join(
                [f"行情抓不到，沒辦法自動判斷。{how}，而且 10:00 還在開盤價同一側，才順著跳空方向做；10:20 以後不要追"]
                + (["今天結算：看今天到期的那個月，不要看下個月"] if st else [])
                + [f"微台 {q} 口。停損 {f0(k * a)} 點（{k:g} ATR）、停利 {f0(L['tp'])} 點，一張成交就取消另一張",
                   f"{'13:29' if st else '13:44'} 前平倉，不留倉"]), 4)[0]
    return done("nodata", err)


def run_exit(data_dir, now=None, fetch=fetch_day, dry=False, sleep=None):
    """平倉提醒：今天有做（status＝signal）才推。用 10:00 以後的 1 分K 看停損停利碰到了沒。
    sleep 有給（正式執行）：推完等到收盤，記下照規則的結果。"""
    clock = now if callable(now) else (lambda: now) if now else (lambda: datetime.now(TPE).replace(tzinfo=None))
    t = clock()
    day = t.strftime("%Y-%m-%d")
    p = os.path.join(data_dir, "gap10.json")
    c = read_json(p, {}) or {}
    if c.get("date") == day and c.get("status") == "nodata" and c.get("warned"):      # 早上請使用者自己看的那天：也提醒平倉
        st = settle_day(day)
        if not dry and not c.get("exitAt") and (13, 20 if st else 30) <= (t.hour, t.minute) and swing.send(
                f"台指｜跳空單 {'13:29' if st else '13:44'} 前平倉", "今天早上是請你自己看的：有做的話現在就平倉，停損、停利單記得取消。沒做就不用管", 4)[0]:
            c["exitAt"] = t.strftime("%H:%M")
            json.dump(c, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        return None
    if c.get("date") != day or c.get("status") != "signal":
        print("今天沒有要平倉的跳空單", c.get("date"), c.get("status")); return None
    if c.get("exitAt"):
        return finish(data_dir, c, clock, fetch, sleep) if sleep and not dry else None
    if not c.get("settle") and (t.hour, t.minute) < (13, 30):
        print("還沒到平倉提醒的時間"); return None
    d, a, e = c["dir"], c["atr"], c["entry"]
    q, k = size(400000 if dry else swing.capital_now(), a, c.get("risk", RISK_OLD))
    end = "13:29" if c.get("settle") else "13:44"
    hit = px = None
    try:
        m = fetch()
        if m["cdate"] == day:
            px, how, at = walk(m["ticks"], d, e, k * a, TP_K * a, end)
            hit = (at, how, px) if how else None
    except Exception as ex:  # noqa
        print("抓價失敗", repr(ex)[:150])
    if q:
        if hit:
            title = f"台指｜跳空單 {hit[0]} 已碰到{hit[1]}"
            body = f"{'多' if d > 0 else '空'}單 {f0(e)} 進，{hit[1]} {f0(hit[2])}（{(hit[2] - e) * d:+,.0f} 點）\n照規則已經出場；還沒出的話現在就平倉。另一張還掛著的單記得取消"
        else:
            title = f"台指｜跳空單 {end} 前平倉"
            body = (f"{'多' if d > 0 else '空'}單 {f0(e)} 進" + (f"，現在 {f0(px)}（{(px - e) * d:+,.0f} 點，{q} 口約 {(px - e) * d * swing.MULT * q:+,.0f} 元）" if px else "")
                    + "\n不管賺賠都平倉，不留到夜盤；停損、停利單記得取消")
        if dry:
            print(title + "\n" + body)
        else:
            ok, r = swing.send(title, body, 5)
            if not ok:
                print("推播失敗", r)
                if os.environ.get("SWING_LIVE") == "1" and os.environ.get("NTFY_TOPIC"):
                    return None                     # 不記 exitAt，下一次觸發再試
    c["exitAt"] = t.strftime("%H:%M")
    if not dry:
        json.dump(c, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        if sleep:
            finish(data_dir, c, clock, fetch, sleep)
    return c


def finish(data_dir, c, clock, fetch, sleep):
    """等日盤收盤，用 1 分K 記下照規則的結果（停損 0.75 和 0.5 ATR 兩種）。抓不到就算了，signals.py 會用 15 分K 估。"""
    day = c["date"]
    if day in load_log(data_dir):
        return c
    end = "13:29" if c.get("settle") else "13:44"
    stop = clock().replace(hour=13, minute=int(end[3:]) + 1, second=20, microsecond=0)
    while clock() < stop:
        sleep(5)
    for i in range(4):
        try:
            m = fetch()
            if m["cdate"] == day and m["ticks"] and m["ticks"][-1][0] >= end:
                g = {"dir": c["dir"], "entry": c["entry"]}
                for k, sfx in ((SL_K, ""), (SL_SMALL, "S")):
                    x, how, _ = walk(m["ticks"], c["dir"], c["entry"], k * c["atr"], TP_K * c["atr"], end)
                    g["exit" + sfx], g["how" + sfx] = round(x, 1), how or end
                save_log(data_dir, day, g)
                print("記下結果", g)
                return c
        except Exception as e:  # noqa
            print("收盤價抓取失敗", repr(e)[:150])
        sleep(15)
    return c


def auto(t):
    """沒指定模式（GitHub cron 備援）時看台北時間：09:50～10:20 進場檢查、13:20～13:44 平倉提醒，其他時間不做事。"""
    m = t.hour * 60 + t.minute
    return "entry" if 590 <= m < 620 else "exit" if 800 <= m < 824 else ""


if __name__ == "__main__":
    data = os.path.join(ROOT, "data")
    mode = next((x for x in sys.argv[1:] if x in ("entry", "exit")), "") or auto(datetime.now(TPE))
    if mode == "entry":
        run_entry(data, dry="--dry" in sys.argv)
    elif mode == "exit":
        run_exit(data, dry="--dry" in sys.argv, sleep=time.sleep)
    else:
        print("不是檢查時間")
