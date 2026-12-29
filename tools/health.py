"""規則健康檢查：每個交易日收盤後記一筆「規則還可不可靠」（update.yml 在 signals.py 之後跑）。只記錄、只提醒，不改規則、口數和部位。

想法（研究：research 分支 research/swing_2026_12/health/，2026/12/23）：
賺賠不能直接看出規則有沒有失效，因為大盤好的時候亂做也賺、大盤差的時候好規則也賠。所以每天同時跑三種版本，把規則的報酬拆成三塊：
  環境＝「假訊號」的平均報酬：把外資 z 整段錯開日期（SHIFTS 種錯法），行情、停損、濾網、0050 都照真的跑 → 沒有外資資訊時，這套做法本來會賺多少
  訊號＝鄰近 9 組參數（z 看 4／5／6 天 × 門檻 1.25／1.5／1.75）用真訊號的平均 − 環境 → 外資訊號真正的貢獻
  參數＝現行參數 − 鄰近 9 組平均 → 剛好選到這組參數多賺的部分，最可能是運氣（過擬合）
規則 ＝ 環境 ＋ 訊號 ＋ 參數。2018/8/9～2026/12/23 平均每年（簡單相加）和各段數字在 data/health_base.json。

把握度＝外資訊號還有效的機率（confidence()）：每天看「訊號」那一塊（除以自己近 60 天的波動），比較兩種說法哪個比較像：
  有效（每年夏普 SR_ALIVE，約回測的一半，＝2015～2018 沒參與挑規則那段的水準）或已經沒用（平均 0）；每年有 HAZARD 的機率變成沒用、REVIVE 的機率恢復。
燈號：把握度 ≥ YELLOW 綠；RED～YELLOW 黃（檢查資料、成交、零件）；< RED 紅（訊號很可能沒用了，由使用者決定怎麼做）。
  誤報率和多久抓得到用模擬校準，寫在 health_base.json 的 calib；任何只看損益的方法都要一年以上，這裡不會比較快發現慢慢變差。

另外每天記：零件帳本（拿掉一個零件差多少）、會讓訊號變弱的環境（WEAK）、資料檢查、把微台外資也算進去的 z（zTmf）、美元趨勢（觀察中的外匯方案，usd）。

輸出：data/health.csv（一天一列，只往後加、不回頭改；2026/12/23 以前是回算，back=1）、data/health.json（最新一天＋文字；縮小版放進 signals.json 的 health 給頁面卡片）。
有狀況才推播：燈號變色、現行參數近一年比鄰近 9 組少賺超過 PAR_LOW、紀錄落後 GAP_DAYS 個交易日、程式出錯（一天最多一次）。測試：python tests/test_health.py。用法：python tools/health.py [--data DIR] [--offline]
"""
import bisect, csv, json, math, os, sys, time, traceback
from datetime import date, datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import swing  # noqa: E402
import usmkt  # noqa: E402
import signals as S  # noqa: E402
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import foreign  # noqa: E402
import opt_foreign  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NB = [(l, q) for l in (4, 5, 6) for q in (1.25, 1.5, 1.75)]      # 鄰近參數：z 看幾天 × 門檻
SHIFTS = 60                                                       # 幾種假訊號
POOL = ("2018-08-20", "2026-12-23")                               # 假訊號從這段真的 z 裡錯開日期取（固定不動，所以每天重算結果一樣）
MIN_SHIFT = 60                                                    # 至少錯開 60 個交易日
WIN = 250                                                         # 近一年
WARM = 70                                                         # 往前多跑幾天，讓部位接上
VOL_N, VOL_MIN = 60, 0.0015                                       # 訊號那一塊的波動：前 60 天、最低 0.15%（空手太久時不會除以 0）
CLIP = 4.0
PAR_LOW, GAP_DAYS = -10.0, 2                                      # 參數那一塊近一年低於幾個百分點、紀錄落後幾個交易日 → 各推一次
SR_ALIVE, HAZARD, REVIVE, START_P = 1.1, 0.10, 0.10, 0.90          # 有效時的年化夏普、每年失效機率、失效後每年恢復機率、起始把握度
YELLOW, RED = 0.60, 0.40
LIVE = "2026-12-24"                                               # 這天起是真的每天記；以前的列是回算
COLS = ["date", "back", "rule", "env", "sig", "par", "conf", "light", "beat", "rank", "z", "zTmf", "net", "atrPct", "vix", "gap200",
        "weak", "ok", "usd", "usdTrend", "at"]       # rule～par 單位 %；beat＝近一年真訊號贏過幾 % 的假訊號；rank＝現行參數近一年在 9 組裡第幾名
LIGHT = {"green": "綠燈", "yellow": "黃燈", "red": "紅燈"}
# 零件：拿掉它、其他照舊，差多少（key, 名稱）
PARTS = [("futIn", "外資期貨訊號進場"), ("optIn", "外資選擇權訊號進場"), ("futOut", "外資轉空出場（含反手放空）"), ("post", "轉空後放空"),
         ("cut1", "外資大量回補只放空 1 天"), ("postK", "放空口數 ×1.25"), ("spx", "標普急跌不進場"), ("half", "弱勢減半（費半、200 日線）"),
         ("vix", "VIX 加大"), ("adds", "補倉、補口數"), ("boost", "連買加大"), ("etf", "空手抱 0050"), ("etfVol", "0050 看波動買")]
# 訊號以前比較弱的環境（2015～2026 回算，health_base.json 的 weak）
WEAK_NET, WEAK_ATR, WEAK_VIX, WEAK_GAP = 20000, 0.011, 16.0, 0.03
USD_HI, USD_LO = 60, 30                                           # 美元趨勢（觀察中）：台銀即期中間價創 60 日新高＝向上，創 30 日新低＝結束


# ---------- 訊號 ----------
def z_of(rows, look=5, win=60):
    """和 foreign.z_hist 一樣的算法，可換天數：{日期: z}。"""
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


def scaled(z, q):
    """門檻 q 的版本：把 z 縮放成門檻 1.5。"""
    return z if q == 1.5 else {d: x * 1.5 / q for d, x in z.items()}


def shifts(n0, k=SHIFTS):
    """k 種錯開的天數，平均分布在 MIN_SHIFT～n0−MIN_SHIFT。"""
    span = n0 - 2 * MIN_SHIFT
    return [MIN_SHIFT + int(round((i + 0.5) * span / k)) for i in range(k)]


def shifted(z, cal, n0, s):
    """假訊號：交易日曆 cal 的第 i 天用第 (i − s) mod n0 天的真 z。n0 固定，所以新的日子不會改到舊的假訊號。"""
    out = {}
    for i, d in enumerate(cal):
        x = z.get(cal[(i - s) % n0])
        if x is not None:
            out[d] = x
    return out


# ---------- 帳戶淨值（理想部位、不含成本；算法同 signals.rule_equity，多了每天的值和「拿掉零件」的開關） ----------
def equity(tx, R_, es, start, post=True, post_k=None, adds=True, etf="vol"):
    """{日期: 淨值}，start 起。post＝外資轉空後放空、post_k＝放空倍數、adds＝補倉補口數（連買加大不算在內）、etf＝"vol" 看波動買／"full" 買滿／None 不抱。"""
    post_k = S.POST_K if post_k is None else post_k
    txL, runs = R_["txL"], (R_["runs"] if post else [])
    longs = {t["entryDate"]: t for t in txL[1] + ([txL[0]] if txL[0] else [])}
    shorts = {r["entryDate"]: r for r in runs}
    path = {}
    if es and etf:
        live0, S.LIVE_START = S.LIVE_START, start
        try:
            path = dict(S.sleeve_path(es, [(txL[0], txL[1]), (None, [r if r["exitDate"] else {**r, "exitDate": "9999", "why": ""} for r in runs])],
                                      tx if etf == "vol" else None))
        finally:
            S.LIVE_START = live0
    ea = {b["d"]: b["a"] for b in es or []}
    ed = sorted(ea)
    eq, u, v, L, H, out = 1.0, 0.0, 0.0, None, None, {}
    for i in range(1, len(tx)):
        b, p = tx[i], tx[i - 1]
        d, o, pc = b["d"], b["o"], p["c"]
        if d < start:
            continue
        if H and H.get("exitDate") == d and H.get("why") == "夜盤緊急停損":
            eq -= v * (H["exit"] - pc); H, v = None, 0.0
        eq += (u - v) * (o - pc)
        if L and L.get("exitDate") == d and "停損" not in L.get("why", ""):
            L, u = None, 0.0
        if H and H.get("exitDate") == d and "停損" not in (H.get("why") or ""):
            H, v = None, 0.0
        if not L and d in longs:
            L = longs[d]
            u = eq * swing.size_lev(swing.lev_cap(o, p["atr"]), L.get("size", 1.0)) / o
        if L:
            for a in L.get("adds", []):
                if a["date"] == d and (adds or a.get("kind") == "boost"):
                    u = max(u, eq * a["to"] / a["px"])
        if not H and d in shorts and p["atr"]:
            H = shorts[d]
            v = eq * swing.lev_cap(o, p["atr"]) * post_k / o
        if L and L.get("exitDate") == d:
            eq += u * (L["exit"] - o); L, u = None, 0.0
        if H and H.get("exitDate") == d and "停損" in (H.get("why") or ""):
            eq -= v * (H["exit"] - o); H, v = None, 0.0
        eq += (u - v) * (b["c"] - o)
        w = path.get(d, 0.0)
        if w and d in ea:
            k = bisect.bisect_left(ed, d)
            if k:
                eq *= 1 + w * (ea[d] / ea[ed[k - 1]] - 1)
        out[d] = eq
    return out


def rets(eq):
    """每天報酬（第一天用 1 當前一天）。"""
    out, p = {}, 1.0
    for d in sorted(eq):
        out[d] = eq[d] / p - 1
        p = eq[d]
    return out


def run(tx, ZT, ZO, filt, D1, start):
    """線上規則本體 signals.run_rules，只取台指多單和外資轉空後放空（費半、散戶放空不放進來）。"""
    live0, S.LIVE_START = S.LIVE_START, start
    try:
        return S.run_rules(tx, [], ZT, ZO, {}, filt, D1)
    finally:
        S.LIVE_START = live0


def no_boost(f):
    """拿掉連買加大（2026/12/30 起的規則）再跑一次 f()。"""
    keep, swing.BOOST_SUM = swing.BOOST_SUM, float("inf")
    try:
        return f()
    finally:
        swing.BOOST_SUM = keep


# ---------- 每天的三塊 ----------
def decompose(tx, es, filt, frows, orows, start, end=None, nshift=SHIFTS, pool=POOL, keep_fakes=True):
    """start～end 每天：{"dates", "rule", "env", "nb"（9 組平均）, "nbs"（每組）, "fakes"（每種假訊號的 9 組平均）}。"""
    if end:
        tx = [b for b in tx if b["d"] <= end]
    D1 = foreign.day_changes(frows)
    zt = {l: z_of(frows, l) for l in (4, 5, 6)}
    zo = {l: z_of(orows, l) for l in (4, 5, 6)}
    cal = [d for d in sorted(frows) if d >= pool[0]]
    n0 = bisect.bisect_right(cal, pool[1])
    main = rets(equity(tx, run(tx, zt[5], zo[5], filt, D1, start), es, start))
    dates = sorted(main)
    nbs = {}
    for l, q in NB:
        r = main if (l, q) == (5, 1.5) else rets(equity(tx, run(tx, scaled(zt[l], q), scaled(zo[l], q), filt, D1, start), es, start))
        nbs[(l, q)] = [r[d] for d in dates]
    fakes = []
    for s in shifts(n0, nshift):
        ft = {l: shifted(zt[l], cal, n0, s) for l in zt}
        fo = {l: shifted(zo[l], cal, n0, s) for l in zo}
        fd = shifted(D1, cal, n0, s)
        acc = [0.0] * len(dates)
        for l, q in NB:
            r = rets(equity(tx, run(tx, scaled(ft[l], q), scaled(fo[l], q), filt, fd, start), es, start))
            for i, d in enumerate(dates):
                acc[i] += r[d] / len(NB)
        fakes.append(acc)
    env = [sum(f[i] for f in fakes) / len(fakes) for i in range(len(dates))]
    nb = [sum(v[i] for v in nbs.values()) / len(nbs) for i in range(len(dates))]
    return {"dates": dates, "rule": [main[d] for d in dates], "env": env, "nb": nb, "nbs": nbs, "fakes": fakes}


# ---------- 把握度 ----------
def confidence(sig, p0=START_P, sr=SR_ALIVE, hazard=HAZARD, revive=REVIVE, prev=None):
    """sig＝每天的「訊號」報酬（從最早排到最新）。回傳每天的把握度。
    x＝當天 ÷ 前 VOL_N 天的波動（不含當天，截在 ±CLIP）；有效：平均 m＝sr/√252；沒用：平均 0；都用標準常態比較。"""
    m = sr / math.sqrt(252)
    lam, rho = 1 - (1 - hazard) ** (1 / 252), 1 - (1 - revive) ** (1 / 252)
    p, out = p0, []
    for i, x in enumerate(sig):
        w = sig[max(0, i - VOL_N):i] if prev is None else (prev + sig[:i])[-VOL_N:]
        if len(w) >= 20:
            a = sum(w) / len(w)
            sd = max(VOL_MIN, (sum((y - a) ** 2 for y in w) / len(w)) ** 0.5)
            q = max(-CLIP, min(CLIP, x / sd))
            p = p * (1 - lam) + (1 - p) * rho
            k = math.exp(m * q - m * m / 2)
            p = p * k / (p * k + 1 - p)
        out.append(p)
    return out


def light_of(p):
    return "green" if p >= YELLOW else "yellow" if p >= RED else "red"


# ---------- 讀資料（只讀 repo 的檔案） ----------
def tx_bars(data_dir, keep=720):
    """台指日K：hist（2008～）＋滾動檔＋tx_15m 日盤，掛夜盤、均線、ATR。只留最後 keep 根（均線先用全部算好）。"""
    rows = {}
    for src in (os.path.join(data_dir, "hist", "tx_1d.csv"), os.path.join(data_dir, "tx_1d.csv")):
        if os.path.exists(src):
            for r in csv.DictReader(open(src, encoding="utf-8")):
                rows[r["time"]] = [float(r[k]) for k in ("open", "high", "low", "close")]
    p15 = os.path.join(data_dir, "tx_15m.csv")
    if os.path.exists(p15):
        for b in swing.daily_bars(p15):
            rows[b["d"]] = [b["o"], b["h"], b["l"], b["c"]]
    ds = sorted(rows)[-(keep + 220):]
    bars = [{"d": d, "o": rows[d][0], "h": rows[d][1], "l": rows[d][2], "c": rows[d][3]} for d in ds]
    S.attach_night(bars, S.night_bars(p15))
    S.add_ma(S.add_ma(swing.add_atr(bars)), 200, "ma200")
    return bars[-keep:]


def etf_bars(data_dir):
    """0050（還原）：研究檔接上滾動檔。"""
    rows = {}
    for r in csv.DictReader(open(os.path.join(data_dir, "research", "0050_1d.csv"), encoding="utf-8")):
        try:
            rows[r["date"]] = (float(r["close"]), float(r["adjclose"]))
        except (KeyError, ValueError):
            pass
    new = {}
    p = os.path.join(data_dir, "etf_0050.csv")
    if os.path.exists(p):
        for r in csv.DictReader(open(p, encoding="utf-8")):
            new[r["date"]] = (float(r["close"]), float(r["adjclose"]))
    if new:
        f0 = min(new)
        k = new[f0][1] / rows[f0][1] if f0 in rows and rows[f0][1] else 1.0
        rows = {**{d: (c, a * k) for d, (c, a) in rows.items() if d < f0}, **new}
    ds = sorted(rows)[-900:]
    return S.etf_state([{"d": d, "c": rows[d][0], "a": rows[d][1]} for d in ds])


def filters(tx, spx, sox, vix):
    """美股濾網，以及拿掉一個條件的版本。"""
    m = {b["d"]: b for b in tx}
    up = lambda d: bool(d in m and m[d]["ma"] and m[d]["c"] > m[d]["ma"])
    lo = lambda d: bool(d in m and m[d]["ma200"] and m[d]["c"] < m[d]["ma200"])
    memo = {}

    def mk(name, sp, so, vx, below):
        def f(d):
            k = (name, d)
            if k not in memo:
                memo[k] = usmkt.risk_filter(sp, so, d, vx, up(d), lo(d) if below else None)
            return memo[k]
        return f
    return {"all": mk("all", spx, sox, vix, True), "spx": mk("spx", {}, sox, vix, True), "half": mk("half", spx, {}, vix, False), "vix": mk("vix", spx, sox, None, True)}


def parts(tx, es, flt, frows, orows, start, end=None):
    """零件帳本：{key: {日期: 有這個零件 − 拿掉它（當天報酬）}}。"""
    if end:
        tx = [b for b in tx if b["d"] <= end]
    zt, zo, D1 = z_of(frows), z_of(orows), foreign.day_changes(frows)
    f = flt["all"]
    base_R = run(tx, zt, zo, f, D1, start)
    base = rets(equity(tx, base_R, es, start))
    alt = {
        "futIn": lambda: equity(tx, run(tx, {d: min(z, 1.4) for d, z in zt.items()}, zo, f, D1, start), es, start),
        "optIn": lambda: equity(tx, run(tx, zt, {}, f, D1, start), es, start),
        "futOut": lambda: equity(tx, run(tx, {d: max(z, -1.4) for d, z in zt.items()}, zo, f, D1, start), es, start),
        "post": lambda: equity(tx, base_R, es, start, post=False),
        "cut1": lambda: equity(tx, run(tx, zt, zo, f, None, start), es, start),
        "postK": lambda: equity(tx, base_R, es, start, post_k=1.0),
        "spx": lambda: equity(tx, run(tx, zt, zo, flt["spx"], D1, start), es, start),
        "half": lambda: equity(tx, run(tx, zt, zo, flt["half"], D1, start), es, start),
        "vix": lambda: equity(tx, run(tx, zt, zo, flt["vix"], D1, start), es, start),
        "adds": lambda: equity(tx, base_R, es, start, adds=False),
        "boost": lambda: equity(tx, no_boost(lambda: run(tx, zt, zo, f, D1, start)), es, start),
        "etf": lambda: equity(tx, base_R, es, start, etf=None),
        "etfVol": lambda: equity(tx, base_R, es, start, etf="full"),
    }
    out = {}
    for k, _ in PARTS:
        r = rets(alt[k]())
        out[k] = {d: base[d] - r[d] for d in base}
    return base, out


# ---------- 另外抓的兩份小資料（FinMind，失敗不影響其他） ----------
def finmind(dataset, data_id, start):
    url = f"https://api.finmindtrade.com/api/v4/data?dataset={dataset}&data_id={data_id}&start_date={start}&end_date={date.today().isoformat()}"
    j = json.loads(foreign.get(url))
    if j.get("status") != 200:
        raise RuntimeError(str(j.get("msg"))[:100])
    return j.get("data", [])


def load_kv(p, cols):
    if not os.path.exists(p):
        return {}
    return {r["date"]: [float(r[c]) for c in cols] for r in csv.DictReader(open(p, encoding="utf-8"))}


def save_kv(p, cols, rows):
    with open(p, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["date"] + cols)
        for d in sorted(rows):
            w.writerow([d] + [int(x) if float(x).is_integer() else x for x in rows[d]])


def update_tmf(data_dir, offline, log):
    """外資微台（TMF）淨未平倉：data/foreign_tmf.csv。規則的 z 沒算微台，這裡只是記「算進去會不會不一樣」。"""
    p = os.path.join(data_dir, "foreign_tmf.csv")
    rows = load_kv(p, ["net"])
    if not offline:
        try:
            st = (date.fromisoformat(max(rows)) - timedelta(days=5)).isoformat() if rows else (date.today() - timedelta(days=150)).isoformat()
            for r in finmind("TaiwanFuturesInstitutionalInvestors", "TMF", st):
                if r.get("institutional_investors") in ("外資", "外資及陸資"):
                    rows[r["date"]] = [float(r["long_open_interest_balance_volume"]) - float(r["short_open_interest_balance_volume"])]
            save_kv(p, ["net"], rows); log["tmf"] = "ok"
        except Exception as e:  # noqa
            log["tmf"] = "ERR " + repr(e)[:120]
    return {d: v[0] for d, v in rows.items()}


def update_usd(data_dir, offline, log):
    """美元兌台幣（台銀即期買入、賣出）：data/usdtwd.csv。"""
    p = os.path.join(data_dir, "usdtwd.csv")
    rows = load_kv(p, ["buy", "sell"])
    if not offline:
        try:
            st = (date.fromisoformat(max(rows)) - timedelta(days=5)).isoformat() if rows else "2024-01-01"
            for r in finmind("TaiwanExchangeRate", "USD", st):
                if r.get("spot_buy") and r.get("spot_sell") and r["spot_buy"] > 0:
                    rows[r["date"]] = [float(r["spot_buy"]), float(r["spot_sell"])]
            save_kv(p, ["buy", "sell"], rows); log["usd"] = "ok"
        except Exception as e:  # noqa
            log["usd"] = "ERR " + repr(e)[:120]
    return {d: round((v[0] + v[1]) / 2, 4) for d, v in rows.items()}


def usd_trend(mid):
    """{日期: (中間價, 1 向上／0 沒有, 這段從哪天開始, 那天的價, 結束線＝30 日最低)}。創 60 日新高進、創 30 日新低出。"""
    ds = sorted(mid)
    on, since, px, out = 0, None, None, {}
    for i, d in enumerate(ds):
        x = mid[d]
        if i + 1 >= USD_HI and not on and x >= max(mid[k] for k in ds[i - USD_HI + 1:i + 1]):
            on, since, px = 1, d, x
        elif i + 1 >= USD_LO and on and x <= min(mid[k] for k in ds[i - USD_LO + 1:i + 1]):
            on, since, px = 0, d, x
        out[d] = (x, on, since, px, min(mid[k] for k in ds[max(0, i - USD_LO + 1):i + 1]))
    return out


# ---------- 紀錄檔 ----------
def load_log(p):
    if not os.path.exists(p):
        return []
    return [dict(r) for r in csv.DictReader(open(p, encoding="utf-8"))]


def save_log(p, cols, rows):
    with open(p + ".tmp", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, cols); w.writeheader(); w.writerows(rows)
    os.replace(p + ".tmp", p)       # 先寫暫存檔再換上去：跑到一半失敗不會弄壞舊紀錄


def num(x, k):
    v = x.get(k)
    return float(v) if v not in (None, "") else None


def last_before(rows, d):
    k = [x for x in rows if x < d]
    return max(k) if k else None


def check_data(d, tx, frows, orows, es, spx, sox, vix, cftc):
    """資料檢查：[{name, ok, text}]。d＝最後一個台指交易日。"""
    out = []
    add = lambda n, ok, t: out.append({"name": n, "ok": bool(ok), "text": t})
    fl, ol, el = max(frows), max(orows), es[-1]["d"]
    add("外資期貨", fl == d, f"{fl}" + ("" if fl == d else f"（台指到 {d}）"))
    add("外資選擇權", ol == d, f"{ol}" + ("" if ol == d else f"（台指到 {d}）"))
    add("0050", el == d, f"{el}" + ("" if el == d else f"（台指到 {d}）"))
    for n, r in (("標普", spx), ("費半", sox), ("VIX", vix)):
        u = max(r) if r else None
        add(n, u and (date.fromisoformat(d) - date.fromisoformat(u)).days <= 5, u or "沒有資料")
    c = max(cftc) if cftc else None
    add("美國散戶（CFTC）", c and (date.fromisoformat(d) - date.fromisoformat(c)).days <= 14, c or "沒有資料")
    D = [b["d"] for b in tx][-60:]
    miss = [x for x in D if x not in frows]
    add("近 60 天外資缺漏", not miss, "沒有缺" if not miss else "缺 " + "、".join(miss[-3:]))
    ch = foreign.day_changes(frows)
    x = ch.get(fl)
    gaps = [(a, b) for a, b in zip([x["d"] for x in tx][-330:], [x["d"] for x in tx][-329:]) if (date.fromisoformat(b) - date.fromisoformat(a)).days > 13]
    add("台指日K", not gaps, "連續" if not gaps else f"{gaps[-1][0]} 到 {gaps[-1][1]} 中間有缺")
    add("外資單日變化", not x or abs(x["k"]) < 6, f"{x['chg']:+,.0f} 口（{x['k']:+.1f} 倍標準差）" if x else "－")
    return out


def weak_env(net, atrp, vix, gap):
    """訊號以前比較弱的三種環境：[{key, on, now}]。"""
    return [{"key": "net", "on": bool(net is not None and net > WEAK_NET), "now": net and round(net)},
            {"key": "calm", "on": bool(atrp and vix and atrp < WEAK_ATR and vix < WEAK_VIX), "now": [atrp and round(atrp * 100, 2), vix]},
            {"key": "ma200", "on": bool(gap is not None and abs(gap) < WEAK_GAP), "now": gap is not None and round(gap * 100, 1)}]


def words(j, base):
    """給人看的幾句話（程式寫的，不花 token）。"""
    y, h = j["y1"], base["sum"]["2018/8～2026/12"]
    t = [f"{LIGHT[j['light']]}：外資訊號還有效的把握 {j['conf'] * 100:.0f}%（低於 {YELLOW * 100:.0f}% 黃燈、低於 {RED * 100:.0f}% 紅燈）。"]
    t.append(f"近 {y['n']} 個交易日規則 {y['rule']:+.0f}%＝環境 {y['env']:+.0f}%＋訊號 {y['sig']:+.0f}%＋參數 {y['par']:+.0f}%"
             f"（2018 年 8 月起平均每年 {h['rule']:.0f}＝{h['env']:.0f}＋{h['sig']:.0f}＋{h['par']:.0f}）。真訊號贏過 {y['beat']:.0f}% 的假訊號。")
    if j["light"] != "green":
        t.append("先查資料有沒有錯、成交有沒有照規則、下面哪個零件在拖累；燈號只是提醒，不會改口數。")
    if y["sig"] < 0 <= y["rule"]:
        t.append("規則有賺，但靠的是大盤，不是外資訊號：不要因為賺錢就加碼。")
    if y["rule"] < 0 <= y["sig"]:
        t.append("規則在賠，但外資訊號還是正的：是環境差，不是規則壞掉。")
    if y["par"] < PAR_LOW:
        t.append(f"現行參數（5 天、1.5）近一年比鄰近 9 組平均少賺 {-y['par']:.0f}%，在 9 組裡第 {y['rank']} 名：以前多賺的部分可能是運氣。")
    on = [base["weak"][w["key"]]["name"] for w in j["weak"] if w["on"]]
    t.append("會讓訊號變弱的環境：" + ("、".join(on) if on else "現在一項都沒有") + "。")
    bad = [c for c in j["checks"] if not c["ok"]]
    if bad:
        t.append("資料要檢查：" + "；".join(f"{c['name']} {c['text']}" for c in bad) + "。")
    return t


def build(data_dir, offline=False, now=None, nshift=SHIFTS):
    """算到最後一個資料齊全的交易日，補上 health.csv 還沒有的日子。回傳 (health.json 內容, 新增幾列, 要推播的狀況)。"""
    log = {}
    t0 = time.time()
    base = json.load(open(os.path.join(data_dir, "health_base.json"), encoding="utf-8"))
    tx = tx_bars(data_dir)
    es = etf_bars(data_dir)
    spx, sox = usmkt.load(data_dir)
    vix = usmkt.load_vix(data_dir)
    frows, orows = foreign.load(os.path.join(data_dir, "foreign.csv")), opt_foreign.load(os.path.join(data_dir, "opt_foreign.csv"))
    cftc = S.load_cftc(os.path.join(data_dir, "cftc_nq.csv"))
    tmf, usd = update_tmf(data_dir, offline, log), usd_trend(update_usd(data_dir, offline, log))
    lp, pp = os.path.join(data_dir, "health.csv"), os.path.join(data_dir, "health_parts.csv")
    rows, prow = load_log(lp), load_log(pp)
    for q in prow:
        for k, _ in PARTS:
            q[k] = q.get(k) or 0          # 以前的紀錄沒有這個零件（新加的）→ 當成 0
    have = {r["date"] for r in rows}
    last = tx[-1]["d"]
    D = [b["d"] for b in tx]
    full = [d for d in D if d in frows and d in orows and d <= es[-1]["d"]]      # 資料齊全的日子；最後一天不齊就等下一次再記
    todo = [d for d in D if d not in have and d <= full[-1] and (not rows or d > rows[-1]["date"])]
    light0 = rows[-1]["light"] if rows else None
    par0 = sum(float(q["par"]) for q in rows[-WIN:])
    try:
        behind0 = json.load(open(os.path.join(data_dir, "health.json"), encoding="utf-8")).get("behind") or 0
    except (OSError, ValueError):
        behind0 = 0
    x = None
    if todo or not os.path.exists(os.path.join(data_dir, "health.json")):
        flt = filters(tx, spx, sox, vix)
        end = full[-1]
        start = D[max(1, bisect.bisect_right(D, end) - WIN - WARM - len(todo))]
        x = decompose(tx, es, flt["all"], frows, orows, start, end, nshift)
        base_r, P = parts(tx, es, flt, frows, orows, start, end)
        ix = {d: i for i, d in enumerate(x["dates"])}
        zt = foreign.z_all(os.path.join(data_dir, "foreign.csv"))
        alt = {d: {"net": r["net"] + tmf[d] / 20} if d in tmf else {"net": r["net"]} for d, r in frows.items()}
        zalt = z_of(alt) if tmf else {}
        tm = {b["d"]: b for b in tx}
        fmt = lambda v, n=3: "" if v is None else round(v, n)
        for d in todo:
            i = ix[d]
            sig = x["nb"][i] - x["env"][i]
            prev = [float(r["sig"]) / 100 for r in rows[-VOL_N:]]
            conf = confidence([sig], p0=float(rows[-1]["conf"]) if rows else START_P, prev=prev)[0]
            a = max(0, i - WIN + 1)
            real = sum(x["nb"][a:i + 1])
            beat = 100.0 * sum(sum(f[a:i + 1]) < real for f in x["fakes"]) / len(x["fakes"])
            mine = sum(x["rule"][a:i + 1])
            rank = 1 + sum(sum(v[a:i + 1]) > mine for k, v in x["nbs"].items() if k != (5, 1.5))
            b = tm[d]
            v0 = last_before(vix, d)
            vx = vix[v0][3] if v0 else None
            gap = b["c"] / b["ma200"] - 1 if b.get("ma200") else None
            net = frows[d]["net"] if d in frows else None
            wk = weak_env(net, b["atr"] / b["c"], vx, gap)
            ck = check_data(last, tx, frows, orows, es, spx, sox, vix, cftc) if d == last else []
            u = usd.get(d) or (usd[last_before(usd, d)] if last_before(usd, d) else None)
            rows.append({"date": d, "back": 0 if d >= LIVE else 1, "rule": fmt(x["rule"][i] * 100), "env": fmt(x["env"][i] * 100), "sig": fmt(sig * 100),
                         "par": fmt((x["rule"][i] - x["nb"][i]) * 100), "conf": round(conf, 4), "light": light_of(conf), "beat": round(beat), "rank": rank,
                         "z": fmt(zt.get(d), 2), "zTmf": fmt(zalt.get(d), 2) if d in tmf else "", "net": "" if net is None else round(net), "atrPct": fmt(b["atr"] / b["c"] * 100, 2),
                         "vix": fmt(vx, 2), "gap200": fmt(gap and gap * 100, 1), "weak": sum(w["on"] for w in wk), "ok": int(all(c["ok"] for c in ck)) if ck else "",
                         "usd": u[0] if u else "", "usdTrend": u[1] if u else "", "at": (now or datetime.now(timezone.utc)).strftime("%Y-%m-%dT%H:%M:%SZ")})
            prow.append({"date": d, **{k: fmt(P[k][d] * 100) for k, _ in PARTS}})
        if todo:
            save_log(lp, COLS, rows)
            save_log(pp, ["date"] + [k for k, _ in PARTS], prow)
    r = rows[-1]
    y1, live = rows[-WIN:], [q for q in rows if str(q["back"]) == "0"]
    tot = lambda L, k: round(sum(float(q[k]) for q in L), 1)
    b = next(q for q in reversed(tx) if q["d"] == r["date"])
    f2 = lambda k: num(r, k)
    pl = [q for q in prow if q["date"] >= LIVE]
    dd = pk = cum = 0.0
    eq = 1.0
    top = 1.0
    for q in live:
        eq *= 1 + float(q["rule"]) / 100
        top = max(top, eq)
        dd = eq / top - 1
    u = usd.get(r["date"]) or (usd[max(usd)] if usd else None)
    out = {"updated": (now or datetime.now(timezone.utc)).strftime("%Y-%m-%dT%H:%M:%SZ"), "date": r["date"], "live": LIVE, "conf": float(r["conf"]), "light": r["light"],
           "lines": {"yellow": YELLOW, "red": RED},
           "y1": {"n": len(y1), "from": y1[0]["date"], **{k: tot(y1, k) for k in ("rule", "env", "sig", "par")}, "beat": float(r["beat"]), "rank": int(r["rank"]), "of": len(NB)},
           "liveSum": {"n": len(live), **{k: tot(live, k) for k in ("rule", "env", "sig", "par")}, "eq": round(eq, 4), "dd": round(dd * 100, 1)},
           "parts": [{"key": k, "name": n, "y1": round(sum(float(q[k]) for q in prow[-WIN:]), 1), "live": round(sum(float(q[k]) for q in pl), 1),
                      "hist": base["parts"].get(k)} for k, n in PARTS],
           "weak": weak_env(f2("net"), (f2("atrPct") or 0) / 100, f2("vix"), None if f2("gap200") is None else f2("gap200") / 100),
           "checks": check_data(last, tx, frows, orows, es, spx, sox, vix, cftc),
           "z": f2("z"), "zTmf": f2("zTmf"),
           "usd": u and {"date": max(k for k in usd if k <= r["date"]), "mid": u[0], "up": bool(u[1]), "since": u[2], "from": u[3], "exit": u[4]},
           "series": [[q["date"], round(float(q["conf"]), 3)] for q in rows[-WIN:]][::5] + [[r["date"], round(float(r["conf"]), 3)]],
           "log": log}
    out["avg"] = {k: base["sum"]["2018/8～2026/12"][k] for k in ("rule", "env", "sig", "par")}
    out["ago"] = round(float(rows[-21]["conf"]) * 100) if len(rows) > 20 else None      # 20 個交易日前的把握度（頁面卡片用）
    mon = {}
    for q in rows:
        if q["date"] >= "2027":
            mon[q["date"][:7]] = round(float(q["conf"]) * 100)
    out["mon"] = [[k, v] for k, v in sorted(mon.items())]                              # 2027 起每月最後一天；以前的寫在頁面裡
    out["text"] = words(out, base)
    out["behind"] = sum(q > r["date"] for q in D)                                # 還有幾個交易日沒記（當天資料還沒到是 1）
    out["secs"] = round(time.time() - t0, 1)
    ev = ["light"] if light0 is not None and light0 != r["light"] else []
    ev += ["par"] if out["y1"]["par"] < PAR_LOW <= par0 else []
    ev += ["behind"] if out["behind"] >= GAP_DAYS > behind0 else []
    return out, len(todo), ev


def notify(j, ev):
    """每種狀況各推一次。"""
    msg = {"light": (f"規則健康檢查｜變成{LIGHT[j['light']]}（把握 {j['conf'] * 100:.0f}%）", {"green": 3, "yellow": 4, "red": 5}[j["light"]]),
           "par": (f"規則健康檢查｜現行參數近一年比鄰近參數少賺 {-j['y1']['par']:.0f}%", 4),
           "behind": (f"規則健康檢查｜紀錄停在 {j['date']}，資料沒到齊", 4)}
    return [swing.send(msg[k][0], "\n".join(j["text"]) + "\n只提醒，不改規則、口數和部位。", msg[k][1]) for k in ev] or None


def fail(data_dir, e, now=None):
    """程式出錯：記在 health.json 的 err，一天最多推一次（update.yml 一天跑十幾次）。下次跑成功 err 就消失。"""
    p = os.path.join(data_dir, "health.json")
    try:
        j = json.load(open(p, encoding="utf-8"))
    except (OSError, ValueError):
        j = {}
    day = ((now or datetime.now(timezone.utc)) + timedelta(hours=8)).strftime("%Y-%m-%d")
    first = (j.get("err") or {}).get("day") != day
    j["err"] = {"day": day, "text": f"{type(e).__name__}: {e}"[:200]}
    with open(p + ".tmp", "w", encoding="utf-8") as f:
        json.dump(j, f, ensure_ascii=False, indent=1)
    os.replace(p + ".tmp", p)
    return swing.send("規則健康檢查｜今天沒跑成功", f"最後一筆是 {j.get('date', '－')}。原因：{j['err']['text']}\n進出場訊號和推播不受影響。", 4) if first else None


if __name__ == "__main__":
    dd_ = os.path.join(ROOT, "data")
    if "--data" in sys.argv:
        dd_ = sys.argv[sys.argv.index("--data") + 1]
    try:
        j, n, ev = build(dd_, offline="--offline" in sys.argv)
    except Exception as e:  # noqa
        traceback.print_exc()
        print("推播", fail(dd_, e))
        try:
            S.put_health(dd_)
        except Exception:  # noqa
            pass
        sys.exit(1)
    j["push"] = notify(j, ev)
    json.dump(j, open(os.path.join(dd_, "health.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    try:
        S.put_health(dd_)      # 頁面的「規則健康檢查」卡片讀 signals.json 的 health
    except Exception as e:  # noqa
        print("signals.json 沒補上 health：", e)
    print(f"規則健康檢查 {j['date']}：新增 {n} 天，{j['secs']} 秒", j["log"])
    print("\n".join(j["text"]))
