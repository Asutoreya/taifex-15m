"""台股轉弱備案：各國股市強弱排名、備案這個月該抱什麼、現在要不要從「日線波段規則」換過去。只記錄和提醒，不改規則、口數、部位。

為什麼要有（研究：research/world_2026_12/README.md，2026/12/27）：
外資訊號如果沒用了、市場又長期緩跌，現行規則一年大約 −9%（同一套規則配上沒用的訊號，放到日本、香港、中國、韓國、台灣的 8 段緩跌期，中位數平均）。
那時換成這個備案，同樣 8 段平均一年 +3%。備案平常賺得比規則少很多，所以只有規則不行的時候才換。

什麼時候換（trig_step，標準倍數和小帳戶各看各的）：
- 健康檢查的把握度 < RED（紅燈），或規則帳戶從高點掉到檢查線（100 萬以上 −25%、低於 100 萬 −30%）→ 換成備案
- 把握度回到 BACK 以上，而且規則帳戶回到離檢查線 GAP 以上（−15%／−20% 以內）→ 換回規則
- 只有台股弱、訊號還有效 → 不換：模擬裡照做和換過去差不多。加上「台股也要在 200 日線下才換」反而沒用：緩跌期一年 −8%，和硬撐差不多（反彈會一直把人換回規則）。

備案抱什麼（picks／weights；每月最後一個美股交易日收盤決定，隔天買）：
- 美國 40%、8 個買得到的市場裡最強的 3 個共 40%、黃金 20%。強弱＝3、6、12 個月報酬（美元、含息）在 8 個裡的名次平均；手上的掉出前 5 名才換。
- 每一份收盤都要在自己的 200 日線上才抱，不在線上的那一份放美元短債。1 倍，不開槓桿。和目標差不到 10 個百分點（BAND）的不動。台股也在 8 個裡面：還強就會被選到。
2001/7～2026/12 台幣計、扣成本：每年 8.9%、最大回檔 −18%；台股（EWT）一直抱也是 8.9%，但最大回檔 −62%。隨便挑 3 個市場、其他不變也有 7.7%：
賺的主要是分散和「跌破 200 日線就離開」，不是猜對哪一國。

利率、景氣分數（macro；BIS 政策利率和 CPI、OECD 信心指標，一週抓一次）只給頁面看，不進備案的選擇：
43 個市場 1998～2026 合起來只多一點點幫助（前三分之一一年多賺約 2%），用來在 8 個裡挑國家沒有比較好。新聞同樣不進選擇，由每週排程整理、記分（頁面的成績單）。

輸出 data/world.json（頁面用）、data/world_state.json（換過去了沒、推過什麼）、data/world_macro.json（總經原始數字）、data/world_log.csv（2026/12/31 起每個月底的決定和報酬，只往後加）。
推播（和其他工具一樣要 SWING_LIVE=1、NTFY_TOPIC）：該換過去、該換回來各一次；備案進行中，每個月底名單有變就推。口數和金額只寫在推播，公開檔案不寫資金。
測試：python tests/test_world.py。用法：python tools/world.py [--data DIR] [--offline] [--force]
"""
import bisect, csv, io, json, os, sys, time, traceback, urllib.parse, zipfile
from datetime import date, datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mktdays  # noqa: E402
import swing  # noqa: E402
import usmkt  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# 代號, 名稱, 美國掛牌 ETF（美元、含息）, BIS 國別, OECD 國別
MK = [("US", "美國", "SPY", "US", "USA"), ("JP", "日本", "EWJ", "JP", "JPN"), ("KR", "韓國", "EWY", "KR", "KOR"), ("CN", "中國", "FXI", "CN", "CHN"),
      ("IN", "印度", "INDY", "IN", "IND"), ("VN", "越南", "VNM", None, None), ("EU", "歐元區", "EZU", "XM", "EA20"), ("TW", "台灣", "EWT", None, None),
      ("DE", "德國", "EWG", "XM", "DEU"), ("FR", "法國", "EWQ", "XM", "FRA"), ("GB", "英國", "EWU", "GB", "GBR"), ("IT", "義大利", "EWI", "XM", "ITA"),
      ("ES", "西班牙", "EWP", "XM", "ESP"), ("NL", "荷蘭", "EWN", "XM", "NLD"), ("CH", "瑞士", "EWL", "CH", "CHE"), ("SE", "瑞典", "EWD", "SE", "SWE"),
      ("CA", "加拿大", "EWC", "CA", "CAN"), ("AU", "澳洲", "EWA", "AU", "AUS"), ("HK", "香港", "EWH", "HK", None), ("SG", "新加坡", "EWS", None, None),
      ("MY", "馬來西亞", "EWM", "MY", None), ("TH", "泰國", "THD", "TH", None), ("ID", "印尼", "EIDO", "ID", "IDN"), ("PH", "菲律賓", "EPHE", "PH", None),
      ("BR", "巴西", "EWZ", "BR", "BRA"), ("MX", "墨西哥", "EWW", "MX", "MEX"), ("CL", "智利", "ECH", "CL", "CHL"), ("ZA", "南非", "EZA", "ZA", "ZAF"),
      ("PL", "波蘭", "EPOL", "PL", "POL"), ("TR", "土耳其", "TUR", "TR", "TUR"), ("IL", "以色列", "EIS", "IL", "ISR")]
NAME = {m[0]: m[1] for m in MK}
P8 = ["US", "JP", "KR", "CN", "IN", "VN", "EU", "TW"]                 # 台灣掛牌 ETF 買得到的
WORLD = "W"                                                           # 全球平均（ACWI，圖的基準）
SYM = {**{m[0]: m[2] for m in MK}, "GOLD": "GLD", WORLD: "ACWI"}
# 台灣帳戶怎麼買（代號、名稱）
TOOL = {"US": "00646 元大S&P500", "JP": "00645 富邦日本", "KR": "009829 大華韓國KOSPI50", "CN": "00752 中信中國50", "IN": "00652 富邦印度",
        "VN": "00885 富邦越南", "EU": "00709 富邦歐洲", "TW": "006208 富邦台50", "GOLD": "黃金存摺（或券商買台銀金 AU9901）", "BILL": "00864B 中信美國公債0-1"}
LOOKS, N, BUF, MA = (63, 126, 252), 3, 2, 200                         # 3、6、12 個月；最強 3 個；掉出前 5 名才換；200 日線
CORE, ROT, GW = 0.40, 0.40, 0.20                                      # 美國、最強 3 個、黃金
RED, BACK, GAP = 0.40, 0.60, 0.10                                     # 把握度紅燈、回到多少才換回來、規則帳戶要離檢查線多遠
LINES = {"std": -0.25, "small": -0.30}                                # 規則帳戶檢查線：signals.ACCT_CHECK、ACCT_CHECK_S（測試會比對）
PX0, START, LIVE = "2021-10-01", "2022-12-01", "2026-12-31"           # 抓價起點；從哪個月底開始排名單；這天起的月底決定記進 world_log.csv
FEES = {"US": 0.012, "GOLD": 0.005, "BILL": 0.004}; FEE, TC = 0.016, 0.002   # 每年成本（台灣掛牌 ETF 實際落後的幅度）、每次買賣
BAND = 0.10                                                           # 和目標差 10 個百分點以上才動（名單一變至少差 13，漲跌造成的小偏離不用管）
MACRO_DAYS, POL_DAYS, WEEKS = 6, 45, 160                              # 總經幾天抓一次；政策利率超過幾天沒更新就不用；圖和記分用幾週的週收盤
LOGC = ["date", "picks", "weights", "eq", "tw", "at"]


# ---------- 抓資料 ----------
def fetch_px(sym, log):
    """{日期: 還原收盤}（Yahoo，美元；TWD=X 是匯率）。還沒收盤的那天不要。"""
    q = f"?period1={int(datetime.fromisoformat(PX0 + 'T00:00:00+00:00').timestamp())}&period2=9999999999&interval=1d&events=div%7Csplit&includeAdjustedClose=true"
    for k in range(4):
        try:
            r = json.loads(usmkt._get(f"https://query{1 + k % 2}.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(sym)}{q}"))["chart"]["result"][0]
            off = r["meta"].get("gmtoffset", 0); c = r["indicators"]["quote"][0]["close"]
            adj = ((r["indicators"].get("adjclose") or [{}])[0]).get("adjclose") or c
            out = {}
            for i, t in enumerate(r["timestamp"]):
                v = adj[i] if adj[i] is not None else c[i]
                d = datetime.fromtimestamp(t + off, timezone.utc).strftime("%Y-%m-%d")
                if v and usmkt.is_closed(d):
                    out[d] = float(v)
            if len(out) > 300:
                return out
        except Exception as e:  # noqa
            log[sym] = repr(e)[:120]
        time.sleep(1 + 2 * k)
    return None


def align(raw, limit=6):
    """照 SPY 的日期排好：{代號: [收盤…]}；少一天就用前一天的，最多補 limit 天。"""
    ds = sorted(raw["US"]); out = {}
    for k, s in raw.items():
        ks = sorted(s); col = []
        for d in ds:
            j = bisect.bisect_right(ks, d) - 1
            ok = j >= 0 and (date.fromisoformat(d) - date.fromisoformat(ks[j])).days <= limit + 3
            col.append(s[ks[j]] if ok else None)
        out[k] = col
    return ds, out


# ---------- 排名、名單 ----------
def pct_rank(v):
    """{代號: 值} → {代號: 名次百分比 0～1}（越大越強，同分取平均；和 pandas rank(pct=True) 一樣）。"""
    ks = [k for k in v if v[k] is not None]
    return {k: (sum(v[j] < v[k] for j in ks) + (sum(v[j] == v[k] for j in ks) + 1) / 2) / len(ks) for k in ks}


def ret(px, k, i, n):
    a = px[k][i - n] if i >= n else None
    return px[k][i] / a - 1 if a and px[k][i] else None


def strength(px, i, keys):
    """3、6、12 個月報酬的名次平均（0～1），同分看 6 個月（8 個市場常常同分，不定死的話名單會不一樣）。資料不夠的不排。"""
    rs = [pct_rank({k: ret(px, k, i, n) for k in keys}) for n in LOOKS]
    return {k: sum(r[k] for r in rs) / len(rs) + 1e-6 * rs[1][k] for k in keys if all(k in r for r in rs)}


def above(px, k, i, n=MA):
    w = [x for x in px[k][max(0, i - n + 1):i + 1] if x]
    return len(w) >= n * .95 and px[k][i] is not None and px[k][i] > sum(w) / len(w)


def order(s):
    return sorted(s, key=lambda k: (-s[k], P8.index(k) if k in P8 else 99))


def pick(px, i, held):
    """這個月底的 3 個市場：手上的還在前 N+BUF 名就留，空位從最強的補。"""
    r = order(strength(px, i, P8))
    keep = [k for k in held if k in r[:N + BUF]]
    return keep + [k for k in r if k not in keep][:N - len(keep)]


def weights(px, i, picks):
    """每一份在 200 日線上才抱，其餘放美元短債。"""
    w = {}
    if above(px, "US", i):
        w["US"] = CORE
    for k in picks:
        if above(px, k, i):
            w[k] = w.get(k, 0) + ROT / N
    if above(px, "GOLD", i):
        w["GOLD"] = GW
    w = {k: round(v, 4) for k, v in w.items()}
    b = round(1 - sum(w.values()), 4)
    return {**w, **({"BILL": b} if b > 0.001 else {})}


def month_ends(ds):
    """每個月最後一個美股交易日的位置；最後一天要看下一個交易日是不是換月了。"""
    out = [i for i in range(len(ds) - 1) if ds[i][:7] != ds[i + 1][:7]]
    if mktdays.next_day(ds[-1], "US")[:7] != ds[-1][:7]:
        out.append(len(ds) - 1)
    return out


def history(ds, px, start=START, fixed=None):
    """[{i, date, picks, w}…]：從 start 起每個月底的決定。fixed＝world_log.csv 裡已經公布的，照那份不重算（Yahoo 隔天會小改收盤價，剛好在 200 日線邊緣的會翻來翻去）。"""
    held, out = [], []
    for i in month_ends(ds):
        if ds[i] < start:
            continue
        f = (fixed or {}).get(ds[i]); held = f[0] if f else pick(px, i, held)
        out.append({"i": i, "date": ds[i], "picks": held, "w": f[1] if f else weights(px, i, held)})
    return out


def equity(ds, px, H, twd, irx, i0):
    """備案淨值（台幣、扣成本；決定的隔天收盤換，和目標差不到 BAND 的不動）：從 H 裡第 i0 個決定的隔天＝1。回傳 {日期: 淨值}。"""
    H = [h for h in H if h["i"] >= H[i0]["i"]]; at = {h["i"] + 1: h["w"] for h in H}
    v, w, out = 1.0, {"BILL": 1.0}, {}
    for t in range(H[0]["i"] + 1, len(ds)):
        if w and t > H[0]["i"] + 1:
            fx = twd[t] / twd[t - 1]; g = {}
            for k, x in w.items():
                r = 1 + (irx[t - 1] or 0) / 100 / 252 if k == "BILL" else px[k][t] / px[k][t - 1]
                g[k] = x * r * fx * (1 - FEES.get(k, FEE) / 252)
            s = sum(g.values()); v *= s; w = {k: x / s for k, x in g.items()}
        if t in at:
            n, o = at[t], w
            keys = [k for k in {**n, **o} if k != "BILL"]
            z = {k: n.get(k, 0) if abs(n.get(k, 0) - o.get(k, 0)) > BAND else o.get(k, 0) for k in keys}
            v *= 1 - TC * sum(abs(z[k] - o.get(k, 0)) for k in keys)
            w = {**{k: x for k, x in z.items() if x > 0}, "BILL": 1 - sum(z.values())}
        out[ds[t]] = v
    return out


# ---------- 利率、景氣（只給頁面看） ----------
def bis_col(b, where=()):
    """BIS 的寬表 → {國別: {YYYY-MM: 值}}（月資料）。"""
    z = zipfile.ZipFile(io.BytesIO(b)); out = {}
    with z.open(z.namelist()[0]) as f:
        rd = csv.reader(io.TextIOWrapper(f, "utf-8-sig")); h = next(rd)
        cols = [(j, c) for j, c in enumerate(h) if len(c) == 7 and c[4] == "-" and c >= "2023-01" and "Q" not in c]
        iF, iA = h.index("FREQ"), h.index("REF_AREA"); cond = [(h.index(k), v) for k, v in where]
        for r in rd:
            if r[iF] != "M" or any(r[j] != v for j, v in cond):
                continue
            for j, c in cols:
                try:
                    x = float(r[j])
                except (ValueError, IndexError):
                    continue
                if x == x:
                    out.setdefault(r[iA], {})[c] = x
    return out


def bis_daily(b, today):
    """BIS 政策利率的每日資料 → {國別: (最後日期, 現在, 一年前)}。月資料常慢一兩個月（2026/12/27：印度月資料停在 9 月，少了後來的升息），所以用每日的。"""
    z = zipfile.ZipFile(io.BytesIO(b)); out = {}; d0 = (date.fromisoformat(today) - timedelta(days=430)).isoformat()
    with z.open(z.namelist()[0]) as f:
        rd = csv.reader(io.TextIOWrapper(f, "utf-8-sig")); h = next(rd)
        cols = [(j, c) for j, c in enumerate(h) if len(c) == 10 and c[4] == "-" and c >= d0]; iF, iA = h.index("FREQ"), h.index("REF_AREA")
        for r in rd:
            if r[iF] != "D":
                continue
            v = sorted((c, float(r[j])) for j, c in cols if j < len(r) and r[j] not in ("", "NaN"))
            if v:
                y = (date.fromisoformat(v[-1][0]) - timedelta(days=365)).isoformat(); o = [x for c, x in v if c <= y]
                out[r[iA]] = (v[-1][0], v[-1][1], o[-1] if o else None)
    return out


def oecd_long(b, meas, **kw):
    out = {}
    for r in csv.DictReader(io.StringIO(b.decode("utf-8-sig"))):
        if r["MEASURE"] == meas and all(r.get(k) == v for k, v in kw.items()) and r["OBS_VALUE"]:
            out.setdefault(r["REF_AREA"], {})[r["TIME_PERIOD"]] = float(r["OBS_VALUE"])
    return out


def back(ym, n):
    y, m = int(ym[:4]), int(ym[5:7]) - 1 - n
    return f"{y + m // 12}-{m % 12 + 1:02d}"


def last(s, stale=None):
    """最後一個值和月份；太舊（比 stale 早）就不用。"""
    if not s:
        return None, None
    m = max(s)
    return (s[m], m) if stale is None or m >= stale else (None, m)


def macro_now(log, today):
    """{代號: {pol, polDate, pol12, cpi, slope, bci3, cci3, cli3, m}}：每個市場最新的數字（政策利率是每日資料，其他是月資料、最多舊 4 個月）。"""
    ym = today[:7]; st_ = back(ym, 5); B = "https://data.bis.org/static/bulk/"; O = "https://sdmx.oecd.org/public/rest/data/OECD.SDD.STES,"
    fm = f"startPeriod={back(ym, 14)}&dimensionAtObservation=AllDimensions&format=csvfile"; S = {}
    for name, url, conv in (("pol", B + "WS_CBPOL_csv_col.zip", lambda b: bis_daily(b, today)), ("cpi", B + "WS_LONG_CPI_csv_col.zip", lambda b: bis_col(b, (("UNIT_MEASURE", "771"),))),
                            ("cli", O + "DSD_STES@DF_CLI,/.M.LI+BCICP+CCICP...AA...H?" + fm, None), ("fin", O + "DSD_STES@DF_FINMARK,/.M.IRLT+IR3TIB......?" + fm, None)):
        try:
            b = usmkt._get(url, timeout=120)
            if name == "cli":
                S["cli"], S["bci"], S["cci"] = oecd_long(b, "LI", ADJUSTMENT="AA"), oecd_long(b, "BCICP"), oecd_long(b, "CCICP")
            elif name == "fin":
                S["lt"], S["st"] = oecd_long(b, "IRLT"), oecd_long(b, "IR3TIB")
            else:
                S[name] = conv(b)
        except Exception as e:  # noqa
            log["macro_" + name] = repr(e)[:120]
    if len(S) < 5:
        return None
    out = {}
    for k, _, _, b, o in MK:
        r, ms = {}, []
        pd_, p, q = S.get("pol", {}).get(b) or (None, None, None); c, cm = last(S.get("cpi", {}).get(b), st_)
        if p is not None and pd_ >= (date.fromisoformat(today) - timedelta(days=POL_DAYS)).isoformat():     # 太久沒更新的不用：可能漏了最近的升降息
            r["pol"], r["polDate"] = round(p, 3), pd_; ms.append(pd_[:7])
            if q is not None:
                r["pol12"] = round(p - q, 3)
        if c is not None:
            r["cpi"] = round(c, 2); ms.append(cm)
        for a, n in (("bci", "bci3"), ("cci", "cci3"), ("cli", "cli3")):
            x, m = last(S.get(a, {}).get(o), st_)
            if x is not None and back(m, 3) in S[a][o]:
                r[n] = round(x - S[a][o][back(m, 3)], 3); ms.append(m)
        l, lm = last(S.get("lt", {}).get(o), st_)
        if l is not None and lm in S.get("st", {}).get(o, {}):
            r["slope"] = round(l - S["st"][o][lm], 3); ms.append(lm)
        if r:
            r["m"] = min(ms); out[k] = r
    return out


def macro_score(M):
    """利率、景氣各一個分數（0～1，越大越有利）：每一類裡的指標各自排名後平均，至少要有一半的指標。"""
    g = lambda f: pct_rank({k: f(M.get(k) or {}) for k in NAME})
    neg = lambda x: None if x is None else -x
    real = lambda r: r["cpi"] - r["pol"] if "cpi" in r and "pol" in r else None
    C = {"rate": [g(lambda r: neg(r.get("pol12"))), g(real), g(lambda r: r.get("slope"))],
         "econ": [g(lambda r: r.get("bci3")), g(lambda r: r.get("cci3")), g(lambda r: r.get("cli3"))]}
    return {c: {k: sum(r[k] for r in rs if k in r) / sum(k in r for r in rs) for k in NAME if sum(k in r for r in rs) >= 2} for c, rs in C.items()}


# ---------- 要不要換 ----------
def trig_step(prev, conf, dd, line, d):
    """prev＝{on, since, why}；conf＝把握度 0～1，dd＝規則帳戶離高點（負的），None＝沒資料（不動）。"""
    p = dict(prev or {"on": False, "since": None, "why": None})
    if conf is None or dd is None:
        return p
    why = [w for ok, w in ((conf < RED, f"把握度 {conf * 100:.0f}%，紅燈"), (dd <= line + 1e-9, f"規則帳戶從高點掉 {-dd * 100:.0f}%")) if ok]
    if why and not p["on"]:
        return {"on": True, "since": d, "why": "、".join(why)}
    if p["on"] and conf >= BACK and dd > line + GAP:
        return {"on": False, "since": d, "why": f"把握度回到 {conf * 100:.0f}%，規則帳戶離高點 {-dd * 100:.0f}%"}
    return p


def rule_now(data_dir):
    """把握度（health.json）和規則帳戶離高點多少（signals.json）。"""
    rd = lambda f: json.load(open(os.path.join(data_dir, f), encoding="utf-8"))
    try:
        h = rd("health.json"); conf, cd = h["conf"], h["date"]
    except Exception:  # noqa
        conf = cd = None
    try:
        a = rd("signals.json")["ruleAccount"]; dd = {"std": a["dd"], "small": (a.get("small") or a)["dd"]}; ad = a["date"]
    except Exception:  # noqa
        dd, ad = {"std": None, "small": None}, None
    return conf, cd, dd, ad


# ---------- 推播 ----------
def buy_lines(w, capital):
    m = lambda x: f"{capital * x / 10000:,.1f} 萬"
    return [f"{NAME.get(k) or {'GOLD': '黃金', 'BILL': '美元短債'}[k]} {x * 100:.0f}%：{TOOL[k]}，約 {m(x)}" for k, x in sorted(w.items(), key=lambda z: (z[0] == "BILL", z[0] == "GOLD", -z[1]))]


def md(d):
    return f"{int(d[5:7])}/{int(d[8:10])}"


def read_log(path):
    """world_log.csv → {日期: (市場, 權重)}。"""
    if not os.path.exists(path):
        return {}
    return {r["date"]: (r["picks"].split(), {k: float(v) for k, v in (x.split(":") for x in r["weights"].split())}) for r in csv.DictReader(open(path, encoding="utf-8"))}


def msgs(out, st, capital):
    """這次該推的：[(記號, 標題, 內文, 優先度)]。st＝上次的 world_state.json。"""
    key = "small" if swing.is_small(capital) else "std"; now, was = out["trig"][key], (st.get("trig") or {}).get(key) or {"on": False}
    P = out["plan"]; L = []
    if now["on"] and not was["on"]:
        L.append((f"on|{now['since']}", "備案｜規則不行了，換成備案", "\n".join(
            [f"原因：{now['why']}", "1. 明天 08:45 規則的台指單、小型 0050 期貨全部平倉。剛推的新單、當沖單、夜盤單都不要做",
             f"2. 開盤後買這些（照 {md(P['date'])} 的名單）："] + buy_lines(P["w"], capital) +
            ["3. 之後每個月底看一次，要換會再推", f"把握度回到 {BACK * 100:.0f}% 以上、規則帳戶離高點 {-(LINES[key] + GAP) * 100:.0f}% 以內，就換回規則（會推）"]), 5))
    elif was["on"] and not now["on"]:
        L.append((f"off|{now['since']}", "備案｜換回日線波段規則", "\n".join([now["why"], "明天開盤把備案買的都賣掉，之後的新訊號照規則做"]), 5))
    elif now["on"] and st.get("month") and st["month"] != P["date"]:
        o = st.get("w") or {}; ch = [k for k in {**P["w"], **o} if abs(P["w"].get(k, 0) - o.get(k, 0)) > BAND]
        if ch:
            L.append((f"m|{P['date']}", f"備案｜{md(P['date'])} 月底名單有變", "\n".join([f"明天開盤調整成這樣，差不到 {BAND * 100:.0f} 個百分點的不用動："] + buy_lines(P["w"], capital)), 4))
    return L


# ---------- 主程式 ----------
def build(ds, px, M, fixed=None):
    """world.json 的行情部分。"""
    i = len(ds) - 1; H = history(ds, px, fixed=fixed); D = H[-1]; allk = [m[0] for m in MK]
    s_all, s3 = strength(px, i, allk), strength(px, i - 63, allk); s8 = order(strength(px, i, P8)); sc = macro_score(M["v"]) if M else {"rate": {}, "econ": {}}
    pr = pct_rank(s_all); cat = [pr, pct_rank(sc["rate"]), pct_rank(sc["econ"])]
    mix = pct_rank({k: sum(c.get(k, .5) for c in cat) for k in pr}); f0 = lambda x: None if x is None else round(x * 100)
    rows = []
    for k in order(s_all):
        w = [x for x in px[k][i - MA + 1:i + 1] if x]; hi = max(x for x in px[k][i - 251:i + 1] if x)
        rows.append({"k": k, "n": NAME[k], "r": [round(ret(px, k, i, n) * 100, 1) for n in (21, 63, 126, 252)], "ma": round((px[k][i] / (sum(w) / len(w)) - 1) * 100, 1),
                     "dd": round((px[k][i] / hi - 1) * 100, 1), "sp": f0(pr[k]), "sp3": f0(pct_rank(s3).get(k)), "sr": f0(sc["rate"].get(k)), "se": f0(sc["econ"].get(k)), "s": f0(mix[k]),
                     **({"r8": s8.index(k) + 1} if k in s8 else {})})
    wk = [j for j in range(len(ds)) if j == i or date.fromisoformat(ds[j]).isocalendar()[:2] != date.fromisoformat(ds[j + 1]).isocalendar()[:2]][-WEEKS:]
    sig4 = lambda x: None if x is None else float(f"{x:.4g}")
    held = pick(px, i, D["picks"])
    nx = ds[i]
    while mktdays.next_day(nx, "US")[:7] == nx[:7]:
        nx = mktdays.next_day(nx, "US")
    if ds[i] == D["date"]:
        nx = mktdays.next_day(nx, "US")
        while mktdays.next_day(nx, "US")[:7] == nx[:7]:
            nx = mktdays.next_day(nx, "US")
    return {"date": ds[i], "rows": rows, "week": {"d": [ds[j] for j in wk], "p": {k: [sig4(px[k][j]) for j in wk] for k in P8 + ["GOLD", WORLD]}},
            "plan": {"date": D["date"], "picks": D["picks"], "w": D["w"], "next": nx, "now": {"picks": held, "w": weights(px, i, held)},
                     "gold": round((px["GOLD"][i] / (sum(px["GOLD"][i - MA + 1:i + 1]) / MA) - 1) * 100, 1), "hist": [[h["date"], h["picks"], h["w"]] for h in H[-6:]]},
            "tool": TOOL, "macro": {"at": M["at"], "m": max((v["m"] for v in M["v"].values()), default=None)} if M else None}, H


def load(p, dflt=None):
    try:
        return json.load(open(p, encoding="utf-8"))
    except Exception:  # noqa
        return dflt


def save(p, o):
    json.dump(o, open(p, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))


def add_log(path, H, eq, tw):
    """LIVE 起的月底決定一列一列加上去；舊的不改。eq、tw＝備案和台股（EWT 換台幣）從第一次決定隔天起的淨值。"""
    old = list(csv.DictReader(open(path, encoding="utf-8"))) if os.path.exists(path) else []
    have = {r["date"] for r in old}; at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    new = [{"date": h["date"], "picks": " ".join(h["picks"]), "weights": " ".join(f"{k}:{v:g}" for k, v in h["w"].items()), "eq": round(eq.get(h["date"], 1), 4), "tw": round(tw.get(h["date"], 1), 4), "at": at}
           for h in H if h["date"] >= LIVE and h["date"] not in have]
    if new or not os.path.exists(path):
        with open(path, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, LOGC); w.writeheader(); w.writerows(old + new)
    return old + new


def run(data_dir, offline=False, force=False, raw=None):
    log, P = {}, lambda f: os.path.join(data_dir, f)
    old, st = load(P("world.json"), {}), load(P("world_state.json"), {}); today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    want = usmkt_last(); fresh = old.get("date") == want and old.get("plan") and not force
    out = old
    if not fresh and not offline or raw:
        raw = raw or {k: fetch_px(s, log) for k, s in SYM.items()}
        fx, ir = raw.pop("TWD", None) or fetch_px("TWD=X", log), raw.pop("IRX", None) or fetch_px("^IRX", log)
        need = P8 + ["GOLD", WORLD]; bad = [k for k in need if not raw.get(k)]
        if bad or not fx or not ir:
            log["px"] = "缺 " + "、".join(bad + ([] if fx else ["TWD"]) + ([] if ir else ["IRX"]))
        else:
            M = load(P("world_macro.json"))
            if not offline and (not M or (date.fromisoformat(today) - date.fromisoformat(M["at"])).days >= MACRO_DAYS):
                v = macro_now(log, today)
                if v:
                    M = {"at": today, "v": v}; save(P("world_macro.json"), M)
            ds, px = align({**{k: v for k, v in raw.items() if v}, "_FX": fx, "_IR": ir}); twd, irx = px.pop("_FX"), px.pop("_IR")
            for k in [m[0] for m in MK]:
                px.setdefault(k, [None] * len(ds))
            out, H = build(ds, px, M, read_log(P("world_log.csv")))
            L = [j for j, h in enumerate(H) if h["date"] >= LIVE]
            if L and H[L[0]]["i"] + 1 < len(ds) or L and not os.path.exists(P("world_log.csv")):
                i1 = H[L[0]]["i"] + 1; eq = equity(ds, px, H, twd, irx, L[0]) if i1 < len(ds) else {}
                tw = {ds[t]: px["TW"][t] * twd[t] / (px["TW"][i1] * twd[i1]) for t in range(i1, len(ds))}
                add_log(P("world_log.csv"), H, eq, tw)
                out["live"] = {"start": H[L[0]]["date"], "date": ds[-1], "eq": round(eq.get(ds[-1], 1), 4), "tw": round(tw.get(ds[-1], 1), 4)}
    if not out.get("plan"):
        print("備案：沒有行情，也沒有舊的 world.json", log); return None
    conf, cd, dd, ad = rule_now(data_dir)
    prev = st.get("trig") or {}
    out["trig"] = {k: trig_step(prev.get(k), conf, dd[k], ln, max(x for x in (cd, ad, "") if x is not None)) for k, ln in LINES.items()}
    out["rule"] = {"conf": None if conf is None else round(conf * 100), "confDate": cd, "date": ad, "dd": {k: None if v is None else round(v * 100, 1) for k, v in dd.items()},
                   "line": {k: round(v * 100) for k, v in LINES.items()}, "red": round(RED * 100), "back": round(BACK * 100), "gap": round(GAP * 100)}
    out["err"] = log or None
    capital = swing.capital_now(); key = "small" if swing.is_small(capital) else "std"; sent = True
    for tag, t, m, pr in msgs(out, st, capital):
        ok, r = swing.send(t, m, pr); sent &= ok or os.environ.get("SWING_LIVE") != "1"
        if not ok:
            print("備案推播沒送出去：", r)      # 公開的 world.json 不寫推了什麼：標準倍數和小帳戶的開關不同步時會看出資金大小
    out["updated"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    new = {"trig": out["trig"], "month": out["plan"]["date"], "w": out["plan"]["w"]}
    if not sent:                                   # 沒送出去：這個帳戶那一份先不更新，下一輪再推
        new = {**new, "trig": {**out["trig"], key: prev.get(key) or {"on": False, "since": None, "why": None}}, "month": st.get("month"), "w": st.get("w")}
    save(P("world_state.json"), new)
    if {k: v for k, v in out.items() if k != "updated"} != {k: v for k, v in old.items() if k != "updated"} or not os.path.exists(P("world.json")):
        save(P("world.json"), out)
    return out


def usmkt_last(now=None):
    """最近一個已經收盤的美股交易日。"""
    d = (now or usmkt.now_utc()).astimezone(usmkt.ZoneInfo("America/New_York")).date()
    while not (mktdays.is_open(d.isoformat(), "US") and usmkt.is_closed(d.isoformat(), "US", now)):
        d -= timedelta(days=1)
    return d.isoformat()


if __name__ == "__main__":
    a = sys.argv[1:]; dd_ = a[a.index("--data") + 1] if "--data" in a else os.path.join(ROOT, "data")
    try:
        o = run(dd_, "--offline" in a, "--force" in a)
        if o:
            t = o["trig"]; print("備案", o["date"], "｜要換嗎：標準", "要" if t["std"]["on"] else "不用", "、小帳戶", "要" if t["small"]["on"] else "不用", "｜把握度", o["rule"]["conf"], "｜", o["plan"]["date"], "的名單", o["plan"]["picks"], o["plan"]["w"], "｜今天算", o["plan"]["now"]["w"], "｜", o.get("err") or "ok")
    except Exception:  # noqa
        traceback.print_exc(); sys.exit(1)
