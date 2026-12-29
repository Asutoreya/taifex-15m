"""【2026/12/28 起停用：swing.SPLIT＝False】帳戶 100 萬以上的兩種分散。使用者決定不分三份、也不做避險三腳，不論資金多少：
分三份的保護大多來自部位變小；避險腳照實際口數、含成本，2000 年起一年只多賺約 1%（research/div_2026_12/README.md）。下面是停用前的說明，數字是舊的估計。

帳戶 100 萬以上才用（2026/12/25～12/27）。signals.py 呼叫 section()，放進 signals.json 的 spread。

1. 外資 z 分三份：看 4、5、6 天的變化各一份，各用三分之一資金，照同一套規則各自進出。
   看 5 天那份就是 signals.py／swing.py 原本推的；這裡算看 4 天、6 天的兩份（部位、下一個開盤要做什麼）。
   為什麼：整套規則最脆弱的地方是「剛好選 5 天」。訊號沒用的世界裡，5 年內從高點掉 35% 的機率 35% → 19%；
   真實訊號年化 104%／Sharpe 2.53／回檔 −21% → 76%／2.30／−20%（賺少一點，換比較不怕選錯天數）。取平均變成一個 z 沒有用，要三份各自進出。
2. 避險三腳：黃金（GLD）、美元（DXY）、美國 10 年債，各自收盤在 100 日均線上（債券＝殖利率在均線下）才抱；
   每腳風險一樣、合計一年波動約 10%。和台指規則同時做，不佔用空手的條件。
   2000 年起一年約 4～6%、Sharpe 0.6～0.7、最大回檔 −15%～−17%（美債那腳用公債期貨是 5.9%／0.72／−14.5%，用殖利率期貨約 4%／0.6／−17%），
   每五年都賺，和台指規則的相關 0。
研究：research/swing_2026_12/flat_night/README.md。測試：python tests/test_spread.py
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import swing  # noqa: E402
import usmkt  # noqa: E402

LOOKS = (4, 6)                       # 5 天那份在 signals.py
TV, MA, SPAN, MAXW = 0.10, 100, 40, 3.0
OZ_GLD, OZ_TAEL = 0.0913, 1.20565    # GLD 一股約幾盎司黃金；1 台兩＝37.5 公克
FILES = {"gld": ("GLD", "gld_1d.csv"), "dxy": ("DX-Y.NYB", "dxy_1d.csv"), "eur": ("EURUSD=X", "eurusd_1d.csv")}


def z_look(rows, look, win=60):
    """外資淨部位「look 天變化」÷ 前 60 天同樣變化的標準差（foreign.z_hist、opt_foreign.z_hist 同一個算法，只有天數不同）。"""
    ds = sorted(rows)
    v = [rows[d]["net"] for d in ds]
    out = {}
    for i in range(look, len(ds)):
        ch = [v[k] - v[k - look] for k in range(max(look, i - win), i)]
        if len(ch) < 40:
            continue
        m = sum(ch) / len(ch)
        sd = (sum((x - m) ** 2 for x in ch) / len(ch)) ** 0.5
        if sd:
            out[ds[i]] = round((v[i] - v[i - look]) / sd, 2)
    return out


def third(look, S, tx, sox, frows, orows, ZU, filt, D1, es, cut):
    """看 look 天的那一份現在的部位和下一個開盤要做的事。S＝signals 模組；cut＝行情差（用 5 天那份規則帳戶的狀態）。"""
    ZT, ZO = z_look(frows, look), z_look(orows, look)
    live0, S.LIVE_START = S.LIVE_START, S.RULE_START
    try:
        R = S.run_rules(tx, sox, ZT, ZO, ZU, filt, D1)
        pos, trades, pend = S.simulate(tx, R["evL"], +1, sizes=R["sizes"], topup=True, add=True, cut=cut)
        ps = S.post_short(tx, pos, trades, pend, D1)
        txS, longs = R["txS"], R["longs"]
        leaving = any(p[0] == "exit" for p in txS[2])
        enter = (not pos and any(p[0] == "enter" for p in pend)) or (not txS[0] and any(p[0] == "enter" for p in txS[2])) or bool(ps and ps["status"] == "pending")
        busy = bool(pos) or bool(txS[0] and not leaving) or bool(ps and ps["status"] == "hold")
        sl = S.sleeve(es, longs + [(txS[0], txS[1])], enter, busy, tx)
    finally:
        S.LIVE_START = live0
    p = next((x for x in pend if x[0] == ("exit" if pos else "enter")), None) or next((x for x in pend if pos and x[0] in ("topup", "add")), None)
    d = tx[-1]["d"]
    return {"look": look, "date": max(ZT) if ZT else None, "z": ZT.get(d), "oz": ZO.get(d),
            "long": pos and {**{k: pos[k] for k in ("entryDate", "entry", "stop", "size")}, "eff": round(swing.eff_lev(pos), 2), "target": round(swing.target_lev(pos), 2), "eq": round(pos["eq"], 4)},
            "pending": p and {"action": p[0], "why": p[1]},
            "post": ps and {k: ps[k] for k in ("status", "entryDate", "entry", "stop", "nightStop", "stopDist", "nightDist", "exit", "why") if ps.get(k) is not None},
            "etf": sl and {k: sl[k] for k in ("action", "held", "weight")}}


def ewm_sd(x, span=SPAN):
    """指數加權標準差（span 40，和研究的 pandas ewm(span).std() 一樣有去偏）。"""
    a = 2 / (span + 1)
    w = [(1 - a) ** (len(x) - 1 - i) for i in range(len(x))]
    s = sum(w)
    m = sum(p * q for p, q in zip(w, x)) / s
    v = sum(p * (q - m) ** 2 for p, q in zip(w, x)) / s
    k = 1 - sum(p * p for p in w) / (s * s)
    return (v / k) ** 0.5 if k > 0 else 0.0


def leg(rows, inverse=False):
    """一腳：{date, close, ma, on, gap, vol}。inverse＝債券（用殖利率算：殖利率在均線下＝債券趨勢向上）。資料不夠回 None。"""
    ds = sorted(rows)[-400:]
    c = [rows[d][3] for d in ds]
    if len(c) < MA + SPAN:
        return None
    ma = sum(c[-MA:]) / MA
    chg = [(b - a) if inverse else (b / a - 1) for a, b in zip(c, c[1:])]
    sd = ewm_sd(chg[-250:])
    on = c[-1] < ma if inverse else c[-1] > ma
    return {"date": ds[-1], "close": round(c[-1], 4), "ma": round(ma, 4), "on": bool(on), "gap": round((c[-1] - ma) if inverse else (c[-1] / ma - 1) * 100, 2), "sd": sd}


def trend(rows, fx):
    """避險三腳：rows＝{gld, dxy, tnx, eur: {日期: [o,h,l,c]}}；fx＝美元兌台幣。每腳帳戶一塊錢要抱多少（w）、1 口值多少台幣（lot）。"""
    share, out = TV / math.sqrt(3), []
    g, x, t = leg(rows.get("gld") or {}), leg(rows.get("dxy") or {}), leg(rows.get("tnx") or {}, True)
    eur = (rows.get("eur") or {})
    eur = eur[max(eur)][3] if eur else None
    for k, v in (("gld", g), ("dxy", x), ("tnx", t)):
        if not v:
            continue
        r = {"k": k, **{q: v[q] for q in ("date", "close", "ma", "on", "gap")}}
        if v["sd"] > 0:
            if k == "tnx":           # 微型 10 年殖利率期貨：1 個百分點 1,000 美元；口數＝每天要承擔的風險 ÷ 1 口每天的風險
                r["perLot"] = round(v["sd"] * 1000 * (fx or 0) * math.sqrt(252) / share) if fx else None     # 帳戶每多少台幣做 1 口
            else:
                w = min(MAXW, share / (v["sd"] * math.sqrt(252)))
                lot = (v["close"] / OZ_GLD * OZ_TAEL if k == "gld" else 12500 * eur if eur else 0) * (fx or 0)
                r["w"] = round(w, 2); r["perLot"] = round(lot / w) if lot else None
        out.append(r)
    return {"tv": round(TV * 100), "n": sum(r["on"] for r in out), "legs": out} if len(out) == 3 else None


def lots(leg_, capital):
    """這一腳做幾口：帳戶 ÷ perLot，四捨五入。頁面的 trLots() 同一套。"""
    return int(capital / leg_["perLot"] + 0.5) if leg_ and leg_.get("on") and leg_.get("perLot") else 0


def fxrate(data_dir):
    import csv
    p = os.path.join(data_dir, "usdtwd.csv")
    if not os.path.exists(p):
        return None
    r = list(csv.reader(open(p, encoding="utf-8")))
    try:
        return float(r[-1][-1])
    except (ValueError, IndexError):
        return None


def section(data_dir, S, tx, sox, frows, orows, ZU, filt, D1, es, cut, offline=False, log=None):
    log = {} if log is None else log
    out = {"cap": swing.SMALL_CAP, "thirds": [third(k, S, tx, sox, frows, orows, ZU, filt, D1, es, cut) for k in LOOKS]}
    try:
        rows = {k: usmkt.update(data_dir, sym, f, offline, log, rng="2y") for k, (sym, f) in FILES.items()}
        rows["tnx"] = usmkt.read(data_dir, "tnx_1d.csv")
        out["trend"] = trend(rows, fxrate(data_dir))
    except Exception as e:  # noqa
        out["trend"] = None
        log["trend"] = "ERR " + repr(e)[:150]
    return out


NAME = {"gld": "黃金", "dxy": "美元", "tnx": "美國 10 年債"}
TOOL = {"gld": ("買", "台幣黃金期貨（1 台兩）"), "dxy": ("賣", "微型歐元期貨 M6E"), "tnx": ("賣", "微型 10 年殖利率期貨 10Y")}


def third_text(t, out, S, capital):
    """看 4 天／6 天那份下一個開盤要做的事；沒有就空的。"""
    c, a, part, cut = out["tx"]["close"], out["tx"]["atr"], swing.share(capital), S.is_cut(out)
    act, ps, e = (t.get("pending") or {}).get("action"), t.get("post") or {}, t.get("etf") or {}
    L = []
    if act == "enter":
        size = (out.get("usFilter") or {}).get("size") or 1.0
        L.append(f"做多 {swing.lots_text(swing.split(part, c, swing.long_lev(c, a, capital, size, cut=cut)))}，停損＝成交價 − {round(swing.INIT_K * a):,} 點")
    elif act == "exit":
        L.append("多單全部出場")
    elif act in ("topup", "add"):
        p = t["long"]
        L.append(f"多單補到約 {p['target']:.2f} 倍：{swing.lots_text(swing.split(part * p['eq'], c, p['target']))}")
    if ps.get("status") == "pending":
        L.append(f"同一個開盤放空 {S.qty(out, capital, 'post')}，停損＝成交價 + {ps['stopDist']:,} 點")
    elif ps.get("status") == "cover":
        L.append("空單回補")
    if e.get("action") in ("buy", "adjust"):
        L.append(f"{'買' if e['action'] == 'buy' else '0050 調整到'} {S.srf_text(part, e['weight'], (out.get('etf') or {}).get('close'))}")
    elif e.get("action") == "sell":
        L.append("小型 0050 期貨全部出場")
    return "；".join(L)


def messages(out, S, capital, was):
    """帳戶 100 萬以上的推播：[(標題, 內文, 記號)]。was＝signals_state.json（避免重複推）。"""
    sp = out.get("spread")
    if not sp or capital < swing.SMALL_CAP:
        return []
    d, M = out["tx"]["date"], []
    for t in sp.get("thirds") or []:
        x = third_text(t, out, S, capital) if t.get("date") == d else ""
        k = f"third{t['look']}"
        if x and was.get(k) != f"{d}|{x}":
            M.append((f"台指｜看 {t['look']} 天那一份：明天 08:45 開盤", f"{x}\n理由：{(t.get('pending') or {}).get('why') or (t.get('post') or {}).get('why') or '照規則'}\n（帳戶 100 萬以上分三份，這一份用 {swing.share(capital) / 10000:,.0f} 萬算）", k, f"{d}|{x}"))
    tr = sp.get("trend")
    if tr:
        now = "".join("1" if g["on"] else "0" for g in tr["legs"])
        if was.get("trend") != now:
            b = [f"{NAME[g['k']]}：{TOOL[g['k']][0]} {TOOL[g['k']][1]} {lots(g, capital)} 口" if g["on"] else f"{NAME[g['k']]}：不做（趨勢向下）" for g in tr["legs"]]
            M.append(("避險三腳有變", "\n".join(b) + f"\n（資金以 {capital / 10000:,.0f} 萬算，三腳合計一年波動約 {tr['tv']}%；收盤在 100 日線上才抱）", "trend", now))
    return M
