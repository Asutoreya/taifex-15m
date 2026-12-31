"""日線波段三套規則的每日狀態（給「日線波段規則」artifact 與推播）：輸出 data/signals.json。

三套規則（研究在 tools/combo_study.py、tools/cftc_study.py；做空研究見 docstring 末）：
1. 台指做多（txLong）：外資期貨 z ≥ +1.5，或外資選擇權 z ≥ +1.5 且台指收盤在 60 日線上（opt_foreign.py）→ 隔天日盤開盤做多微台。
   選擇權進場費半不用（反而大幅變差）。
   美股濾網（tools/usmkt.py，2026/12 起）：標普 500 二十天跌超過 5% → 不進場；否則台指在 200 日線下 → 最多半倉、不加大（2026/12/19 起）；否則 VIX ≥ 25 且台指在季線上 → 不減半、槓桿 ×1.5（size 1.5，2026/12/19 起；總槓桿最多 3 倍＝swing.MAX_LEV，2026/12/20 起）；
   否則費半距 200 日線不到 +10% → 口數減半（size 0.5，追蹤的累積 R 以 R×size 計）。40 萬全台灣帳戶回測 3,864 萬→4,005 萬、回檔 −34.5%→−17.9%、Sharpe 1.85→2.22。
   半倉補倉（2026/12 起）：減半的單，收盤時停損已移到成本以上且收盤賺到 +1R → 下一個開盤補到全倉（pos["top"]，只補一次）。
   補槓桿（2026/12/17 起）：收盤賺錢、實際槓桿低於目標 9 成、明天不出場 → 下一個開盤補回目標槓桿，只加不減、停損不變
   （swing.want_add／retarget；pos["adds"]、pending "add"）。2018/8～2026/12：67 筆裡補倉 10 次、補槓桿 8 次。
   連買加大（2026/12/30 起）：抱著多單或明天要進場時，外資期貨 z 最近 5 個交易日加總 ≥ +7.5 → 下一個開盤實際槓桿 ×1.5，總槓桿上限不變、一筆一次、停損不變
   （swing.want_boost／boost；pos["boost"]、pending "boost"；和進場、補倉、補槓桿同一天時是 pending["boost"]＝加總）。
   2018/8～2026/12 共 16 次：40 萬 111.5%→116.6%、Sharpe 2.61→2.63、回檔不變；小帳戶 166.8%→173.0%（research/z_sum_2026_12/）。
   買法：微台整數口，零頭買正2（swing.split）。
   開盤跳空監測（gap_watch）：訊號日收盤→進場開盤的跳空（ATR），近 8 筆平均明顯高於回測且進場後變差 → 可能被搶跑。
2. 費半兩倍做多（soxLong）：外資期貨 z ≥ +1.5 → 下一個美股交易日開盤；或美國散戶 z ≤ −1.5（CFTC 週二部位、週五公布）→ 下週一美股開盤。
3. 台指做空（txShort）：美國散戶 z ≥ +1.5（散戶大買）且台指收盤在 60 日均線下 → 公布後第一個日盤開盤放空微台。
   有台指多單或外資轉空的空單時不進場；多單進場的同一個開盤先回補。
4. 空手部位（etf）：台灣帳戶沒有微台多空單、美國帳戶沒有費半時，0050 收盤（還原）在自己的 60 日均線上
   → 台灣帳戶抱 0050、美國帳戶（複委託）抱 EWT；跌破就賣。期貨／費半要進場時先賣。
   買幾成（2026/12/17 起）：min(1, 1% ÷ (台指 ATR20 ÷ 台指收盤))，每天收盤重算，和手上差 2 成以上才調（sleeve 的 weight／held／action=adjust）。
   季線換成月線／半年線／20-60 交叉結果相近；空手抱費半自己反而變差。
5. 外資轉空後放空 1～2 天（postShort）：台指做多因外資 z ≤ −1.5 出場時，同一個開盤放空台指，最多持有 2 個交易日。
   第 1 天收盤後看外資台指期淨部位（大台＋小台÷4）的單日變化：回補超過前 60 天單日變化標準差的 0.5 倍（POST_CUT_K、foreign.day_changes）
   → 隔天開盤就回補，只抱 1 天（2026/12/23 起）；沒有就抱滿 2 天，第 2 天之後的開盤回補。外資資料還沒到就先照 2 天。
   2018/8～2026/12 抱滿 2 天的 42 筆裡，回補超過門檻的 16 筆第 2 天平均 −0.41%、勝率 25%；其他 26 筆 +0.45%、65%（research/swing_2026_12/post1/p1_main.py）。
   （下一筆多單先進場就提早回補；停損＝進場價＋2×ATR20，2026/12/17 起，回測沒碰到過）。口數＝全倉目標槓桿 × POST_K（1.25，2026/12/19 起）。
   夜盤緊急停損（2026/12/20 起）：停損價＋0.5×ATR（POST_NIGHT_K），夜盤漲到就在夜盤回補（tx_daily 從 tx_15m.csv 夜盤帶 no／nh／nl）；
   2017/5 起回測沒碰到過，只防 V 型反彈的夜晚（research/swing_2026_12/gemini/r2_night_emergency.py）。2018/8～2026/12：45 筆，勝率 73%，每筆平均 +0.98%（1 倍）；
   第 4 天以後效果消失。費半出場後放空沒有效果，不做。
6. 空手日的早盤跳空單（gap10，2026/12/28 起，tools/gap10.py）：規則沒有台指部位的日子，08:45 開盤和夜盤 05:00 收盤差超過 0.2 ATR、
   10:00 還在開盤價同一側 → 順著跳空做，停損 0.75 ATR、停利 1.5 ATR、13:44 平倉。盤中由 gap10.yml 判斷並推播；這裡只在收盤後重算成績。
共通停損：初始 2×ATR20，移動停損 3×ATR20（做多＝最高價−3ATR 只往上；做空＝最低價＋3ATR 只往下），日盤盤中碰到就出（跳空用開盤價）。
停損只看日盤（2026/12/19 明訂，和回測一致）：夜盤碰到不出場，隔天日盤開盤還過停損就用開盤價出（外資轉空的空單有夜盤緊急停損，例外）。
實戰燈號（track）：累積回檔超過警戒線或連虧太多只提醒檢查（level "check"，2026/12/19 起不再自動減半；81 組鄰近參數裡自動減半 40/41 組讓總 R 變少），超過暫停線才暫停。
   台指做多（2026/12/20 起）改看台灣帳戶的規則淨值（rule_equity：LIVE_START 起，含多單、外資轉空的空單、台指做空、0050，理想部位不取整數）：
   從高點回檔 −25% 提醒、−35% 暫停（ACCT_CHECK／ACCT_STOP）。假訊號裡累積 4R 碰到時帳戶已 −47%，−35% 線停在 −36%，真實 81 組只誤停 1 組（2026/12/23 放空 1～2 天上線後 0 組）
   （research/swing_2026_12/gemini/r2_fake_pause_lines.py、r2_pause_real_and_boost_test.py）。
出場訊號：做多＝外資 z ≤ −1.5；做空＝外資 z ≥ +1.5 或美國散戶 z ≤ −1.5；都在下一個開盤出。

整套回測（40 萬全台灣帳戶、今天的指數級距、含成本，2018/8/9～2026/12/22，research 分支 research/swing_2026_12/page_data.py）：
12/17 以前的規則 4,556 萬、年化 79.6%、Sharpe 2.27、回檔 −20.1% → 現在的規則 1.26 億、103.6%、2.52、−21.2%（放空一律 2 天時 1.01 億、98.2%、2.40、−21.2%）。
參數小改 81 組的中位數：年化 61%、Sharpe 1.87、回檔 −24%（最差 5%：−29%）→ 實際期待請用這一組。

狀態不存檔：每次從 LIVE_START（空手）照規則重跑到最後一根，結果可重現。
美國散戶 z：CFTC TFF 那斯達克100（代碼 20974+）NonRept 淨部位 2 週變化 ÷ 前 52 週「2 週變化」母體標準差（每週取一份，weekly_cftc：CFTC 2026/12/16 起一週公布兩次）。
資料：TX 日K＝data/tx_1d.csv（hist 起始＋tx_15m.csv 日盤）；費半＝Yahoo ^SOX 日K（data/sox_1d.csv）；CFTC＝data/cftc_nq.csv（由 data/hist/cftc_tff.csv 起始，每次抓今年檔補上）。
0050＝Yahoo 0050.TW 日K（data/etf_0050.csv，由 data/research/0050_1d.csv 起始）。
用法：python tools/signals.py [--data DIR] [--offline]
"""
import bisect, csv, io, json, os, sys, time, urllib.request, zipfile
from datetime import date, datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import swing  # noqa: E402  daily_bars / add_atr / send
import usmkt  # noqa: E402  美股濾網
import mktdays  # noqa: E402  台股／美股休市日
import gap10  # noqa: E402  空手日的早盤跳空單
import night  # noqa: E402  空手晚上的美股開盤順勢單
import spread  # noqa: E402  帳戶 100 萬以上的分散（swing.SPLIT＝False，已停用）
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import foreign  # noqa: E402
import opt_foreign  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIVE_START = "2026-12-10"   # 實戰追蹤（燈號、累積 R）從這天起算
# 規則現在手上有什麼：從 RULE_START（空手）連續跑下來，才不會漏掉 LIVE_START 以前進場、還沒出場的單（例：2026/12/8 的台指與費半）。
# 選在美股濾網（費半 200 日線）資料夠長、而且三套規則都空手的日子；和 research 分支從 2018 跑的結果逐筆相同。
RULE_START = "2026-06-01"
BOOST_FROM = "2026-12-30"   # 連買加大上線的日子（只給頁面說明用；2026/6 以後規則沒有遇過，所以不用另外分新舊單）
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


# CFTC 2026/12/16 起一週公布兩次：週三公布週一的部位、週五公布週三的部位（美東 15:30；聖誕、新年等假期會少一次或延後）。
# 規則和回測都是「每週一份、比 2 週前」，所以每週只取一份：週五公布的那份（週三的部位）；
# 那週沒有（假期）就用週一的部位，等到週六早上才算，進場時間和以前一樣是下週一開盤。
SEMI = "2026-12-14"


def cftc_week(d):
    x = date.fromisoformat(d)
    return x - timedelta(days=x.weekday())


def weekly_cftc(net, seen=None, now=None):
    """{部位日期: 淨部位}（可能一週兩份）→ 每週一份。seen＝{部位日期: 第一次抓到的台北日期}：
    週三那份如果過了週六才公布（元旦週延到下週一），那週已經用週一的部位了，不回頭改寫。"""
    seen = seen or {}
    t = (now or usmkt.now_utc()).astimezone(timezone(timedelta(hours=8)))
    out, wk = {d: v for d, v in net.items() if d < SEMI}, {}
    for d in sorted(net):
        if d >= SEMI:
            wk.setdefault(cftc_week(d), []).append(d)
    for w, ds in wk.items():
        full = [d for d in ds if date.fromisoformat(d).weekday() >= 2 and seen.get(d, "") <= (w + timedelta(days=5)).isoformat()]
        sat = datetime(w.year, w.month, w.day, 5, 50, tzinfo=timezone(timedelta(hours=8))) + timedelta(days=5)
        if full:
            out[full[-1]] = net[full[-1]]
        elif t >= sat:          # 只有週一的部位：到週六早上還沒有週三那份 → 這週就用它
            mon = [d for d in ds if date.fromisoformat(d).weekday() < 2] or ds
            out[mon[-1]] = net[mon[-1]]
    return out


def load_cftc(path):
    out = {}
    if os.path.exists(path):
        for r in csv.DictReader(open(path, encoding="utf-8")):
            out[r["date"]] = float(r["net"])
    return out


def load_seen(path):
    if not os.path.exists(path):
        return {}
    return {r["date"]: r["seen"] for r in csv.DictReader(open(path, encoding="utf-8")) if r.get("seen")}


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
    seen, had = load_seen(p), set(net)
    if not offline:
        y = date.today().year
        for yy in ([y - 1, y] if not net or max(net) < f"{y - 1}-12-15" else [y]):
            try:
                net.update(fetch_cftc_year(yy)); log["cftc"] = f"ok {yy}"
            except Exception as e:  # noqa
                log["cftc"] = f"ERR {yy} {repr(e)[:150]}"
    with open(p, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["date", "net", "seen"])
        for d in sorted(net):
            if d not in had and d >= SEMI:
                seen[d] = now_tpe().strftime("%Y-%m-%d")
            w.writerow([d, int(net[d]), seen.get(d, "")])
    return net, seen


def retail_z(net, k=2, win=52):
    ds = sorted(net); v = [net[d] for d in ds]; Z = {}
    for i in range(k + win, len(ds)):
        ch = [v[j] - v[j - k] for j in range(i - win, i)]
        m = sum(ch) / len(ch); sd = (sum((x - m) ** 2 for x in ch) / len(ch)) ** .5
        if sd:
            Z[ds[i]] = (v[i] - v[i - k]) / sd
    return Z


def release(d):
    """規則拿得到這份部位的日子（美國的週五）：下一個開盤（下週一）執行。"""
    if d >= SEMI:
        return (cftc_week(d) + timedelta(days=4)).isoformat()
    return (date.fromisoformat(d) + timedelta(days=3)).isoformat()


# 這些週五是美國聯邦假日，CFTC 不出週五那份（每年底和 mktdays.py 一起補）
CFTC_NO_FRI = {"2026-12-25", "2027-01-01", "2027-06-18", "2027-12-24", "2027-12-31"}


def next_retail(net, seen, ZU):
    """已經公布、規則還沒用到的那份 CFTC（週三公布的週一部位）：先照它算預估的 z 給頁面看，不影響進出場。沒有就 None。
    final＝這週五不出報告，週六就用這份；不然週六會換成週五那份。act／actTw＝過門檻的話，美股／台指哪天開盤執行。"""
    d = max(net) if net else None
    if not d or d < SEMI or (ZU and d <= max(ZU)):
        return None
    w = cftc_week(d)
    fri, sat = (w + timedelta(days=4)).isoformat(), w + timedelta(days=5)
    Z = retail_z(weekly_cftc(net, seen, datetime(sat.year, sat.month, sat.day, 6, 0, tzinfo=timezone(timedelta(hours=8)))))
    if d not in Z:                       # 過了週六才公布的不會用到
        return None
    return {"report": d, "z": round(Z[d], 2), "useAt": sat.isoformat(), "final": fri in CFTC_NO_FRI,
            "act": mktdays.next_day(fri, "US"), "actTw": mktdays.next_day(fri)}


def update_sox(data_dir, offline, log):
    rows = usmkt.update(data_dir, "^SOX", "sox_1d.csv", offline, log)
    keep = sorted(rows)[-KEEP:]
    return swing.add_atr([{"d": d, "o": rows[d][0], "h": rows[d][1], "l": rows[d][2], "c": rows[d][3]} for d in keep]), rows


def drop_closed(rows, days):
    """拿掉台股休市日的列。Yahoo 在颱風假那天（例：2026/10/23）會給一列和前一天一樣的假收盤，季線會多算一天。days＝台指有交易的日期。"""
    if not days:
        return rows
    lo, hi = min(days), max(days)
    return {d: v for d, v in rows.items() if d < lo or d > hi or d in days}


def update_etf(data_dir, offline, log, sym="0050.TW", days=None):
    """0050 日K（收盤與還原收盤）：data/etf_0050.csv。季線用還原收盤算，除息不會假跌破。days＝台指有交易的日期（drop_closed）。"""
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
            meta = res.get("meta", {})
            mt = meta.get("regularMarketTime")
            mkt = (meta.get("regularMarketPrice"), datetime.fromtimestamp(mt + off, timezone.utc)) if mt else None
            fresh = {d: v for d, v in fresh.items() if usmkt.is_closed(d, "TW")}      # 盤中的當日K不算收盤
            rows = merge_etf({d: v for d, v in rows.items() if usmkt.is_closed(d, "TW")}, fresh, mkt)
            log["etf"] = "ok " + (max(fresh) if fresh else "-") + (f"；meta {mkt[1]:%m-%d %H:%M} {mkt[0]}" if mkt else "")
        except Exception as e:  # noqa
            log["etf"] = "ERR " + repr(e)[:150]
    rows = drop_closed({d: v for d, v in rows.items() if usmkt.is_closed(d, "TW")}, days)
    keep = sorted(rows)[-KEEP:]
    with open(p, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["date", "close", "adjclose"])
        for d in keep:
            w.writerow([d] + rows[d])
    return [{"d": d, "c": rows[d][0], "a": rows[d][1]} for d in keep]


def merge_etf(rows, fresh, mkt=None):
    """把 Yahoo 抓到的一年（fresh＝{日期: [收盤, 還原]}）併進舊資料 rows。
    還原價會因新的配息整段重算：抓到的一年蓋掉舊的，更早的照比例接上。
    Yahoo 的台股日K常常少最新一兩天（晚上抓有、半夜又不見）：fresh 沒有的日期保留舊的，不刪；
    mkt＝(regularMarketPrice, 當地時間)：13:30 收盤後、而且比 fresh 最後一天新 → 用它補當天（還原價照前一天的比例）。"""
    if fresh:
        f0 = min(fresh)
        if f0 in rows and rows[f0][1]:
            k = fresh[f0][1] / rows[f0][1]
            old = {d: [v[0], round(v[1] * k, 4)] for d, v in rows.items() if d < f0}
        else:
            old = {d: v for d, v in rows.items() if d < f0}
        old.update({d: v for d, v in rows.items() if d >= f0 and d not in fresh})
        old.update(fresh)
        rows = old
    if mkt and mkt[0] and rows:
        px, t = mkt
        d = t.strftime("%Y-%m-%d")
        if (t.hour, t.minute) >= (13, 30) and t.weekday() < 5 and d > max(rows):
            last = rows[max(rows)]
            rows[d] = [round(px, 2), round(px * (last[1] / last[0] if last[0] else 1), 4)]
    return rows


def etf_state(etf, n=60):
    """每天：還原收盤是否在 n 日均線上。"""
    out = []
    for i, b in enumerate(etf):
        ma = sum(x["a"] for x in etf[i - n + 1:i + 1]) / n if i >= n - 1 else None
        out.append({"d": b["d"], "c": b["c"], "a": b["a"], "ma": ma, "above": ma is not None and b["a"] > ma,
                    "gap": (b["a"] / ma - 1) * 100 if ma else None})
    return out


ETF_VOL = 0.01      # 空手部位：權重＝min(1, 1% ÷ (台指 ATR20 ÷ 台指收盤))
ETF_STEP = 0.20     # 和手上的權重差 2 成以上才調


def etf_weight(tx, d):
    """d 那天收盤後，空手部位該買帳戶的幾成（0～1）。tx：台指日K（有 atr）。"""
    b = next((x for x in reversed(tx or []) if x["d"] <= d and x.get("atr")), None)
    return round(min(1.0, ETF_VOL / (b["atr"] / b["c"])), 2) if b else 1.0


def busy_open(d, systems):
    """d 那天開盤時，期貨／費半有沒有部位（當天開盤進場也算；當天開盤出場不算；盤中停損那天開盤還在，算有）。"""
    for pos, trades in systems:
        if pos and pos["entryDate"] <= d:
            return True
        if any(t["entryDate"] <= d and (t["exitDate"] > d or (t["exitDate"] == d and "停損" in t.get("why", ""))) for t in trades):
            return True
    return False


def night_free(e, d, systems, etf):
    """e 晚上到 d（下一個交易日）早上規則是不是完全空手：這段夜盤沒抱台指單、d 開盤也沒有台指單、d 不抱 0050（etf＝sleeve_path 的 {日期: 權重}）。"""
    over = any(t["entryDate"] <= e and t["exitDate"] >= d for _, tr in systems for t in tr) or any(p and p["entryDate"] <= e for p, _ in systems)
    return not over and not busy_open(d, systems) and not etf.get(d)


def sleeve_path(es, systems, tx):
    """從 LIVE_START 起每天開盤後手上抱幾成：[(日期, 權重)]。前一天收盤決定、當天開盤執行。"""
    held, out = 0.0, []
    for prev, cur in zip(es, es[1:]):
        if cur["d"] < LIVE_START:
            continue
        w = etf_weight(tx, prev["d"]) if prev["above"] and not busy_open(cur["d"], systems) else 0.0
        if w == 0 or held == 0 or abs(w - held) > ETF_STEP * held:
            held = w
        out.append((cur["d"], held))
    return out


def sleeve(es, systems, pend_enter, busy_next, tx=None):
    """空手部位狀態：want＝下一個開盤後應不應該抱；weight＝抱幾成；action＝buy／sell／adjust／hold／cash。
    systems: [(pos, trades)]；pend_enter＝期貨／費半明天進場；busy_next＝明天開盤後還有部位。"""
    if not es or es[-1]["ma"] is None:
        return None
    cur = es[-1]
    path = sleeve_path(es, systems, tx)
    held = path[-1][1] if path else 0.0
    w = etf_weight(tx, cur["d"])
    want = cur["above"] and not busy_next and not pend_enter
    gap = f"{cur['gap']:+.1f}%"
    if pend_enter:
        action, why = ("sell" if held else "cash"), "期貨／費半明天要進場：先賣掉，錢留給期貨"
    elif busy_next:
        action, why = ("sell" if held else "cash"), "期貨／費半持有中：不抱"
    elif not cur["above"]:
        action, why = ("sell" if held else "cash"), f"0050 在季線下（{gap}）"
    elif not held:
        action, why = "buy", f"0050 在季線上（{gap}）"
    elif abs(w - held) > ETF_STEP * held:
        action, why = "adjust", f"台指波動變{'大' if w < held else '小'}：{held * 100:.0f}% → {w * 100:.0f}%"
    else:
        action, why, w = "hold", f"0050 在季線上（{gap}）", held
    near = None
    if cur["gap"] is not None and abs(cur["gap"]) < 2 and not busy_next:
        near = f"0050 離季線只有 {gap}，隨時可能{'跌破' if cur['above'] else '站上'}"
    return {"date": cur["d"], "want": want, "had": held > 0, "held": held, "weight": w if want else 0.0, "weightIf": etf_weight(tx, cur["d"]),
            "action": action, "why": why, "near": near}


POST_DAYS = 2      # 外資轉空後最多放空幾天
POST_CUT_K = 0.5   # 放空第 1 天外資單日回補 ÷ 前 60 天單日變化標準差 > 0.5 → 只放空 1 天（2026/12/23 起；研究分支 research/swing_2026_12/post1/）
WHY2, WHY1, WHYL = "放空 2 天到期", "放空 1 天，外資大量回補", "多單進場，提早回補"
POST_K = 1.25   # 外資轉空後放空的口數＝全倉目標槓桿 × 1.25（2026/12/19 起；research/swing_2026_12/gemini/t8.py：40 萬 98.9%→103.7%、Sharpe 2.32→2.34）
POST_NIGHT_K = 0.5   # 這種空單的夜盤緊急停損＝停損價 ＋ 0.5×ATR（2026/12/20 起）


def post_runs(bars, pos, trades, D1=None):
    """每一筆「外資轉空出場後放空 1～2 天」：[{entryDate, entry, stop, nightStop, exitDate, exit, why, x, c, d1, cut}]，還沒回補的 exitDate＝None。
    D1＝foreign.day_changes()：進場那天 k > POST_CUT_K（外資大量回補）→ cut，隔天開盤就回補；沒給或那天還沒有資料就照 POST_DAYS 天。
    停損＝進場價 ＋ 2×ATR20，日盤盤中碰到就回補（跳空用開盤價）；夜盤漲到 nightStop（停損 ＋ 0.5×ATR）就在夜盤回補
    （bars 有 no／nh 才算；why＝"夜盤緊急停損"，exitDate＝那個夜盤所屬的交易日）；第 POST_DAYS 天之後的開盤回補；多單先進場就同一開盤回補。"""
    ix = {b["d"]: i for i, b in enumerate(bars)}
    ent = [ix[u["entryDate"]] for u in trades + ([pos] if pos else []) if u["entryDate"] in ix]
    out = []
    for t in trades:
        if "外資" not in t.get("why", "") or t["exitDate"] not in ix:
            continue
        x = ix[t["exitDate"]]
        d1 = (D1 or {}).get(t["exitDate"])
        cut = bool(d1 and d1["k"] > POST_CUT_K)
        nent = min([i for i in ent if i > x], default=None)
        c = min([x + (1 if cut else POST_DAYS)] + ([nent] if nent else []))
        a = bars[x - 1].get("atr") if x else None
        e = bars[x]["o"]
        r = {"entryDate": t["exitDate"], "entry": e, "stop": round(e + swing.INIT_K * a, 2) if a else None,
             "nightStop": round(e + (swing.INIT_K + POST_NIGHT_K) * a, 2) if a else None,
             "exitDate": None, "exit": None, "why": None, "x": x, "c": c, "d1": d1, "cut": cut}
        for i in range(x, min(c + 1, len(bars))):
            b = bars[i]   # 第 i 根之前的夜盤（屬於第 i 個交易日）：進場那天之後才有部位
            if i > x and r["nightStop"] and b.get("nh") is not None and b["nh"] >= r["nightStop"]:
                r.update(exitDate=b["d"], exit=max(r["nightStop"], b["no"]), why="夜盤緊急停損")
                break
            if i == c:
                break
            if r["stop"] and b["h"] >= r["stop"]:
                r.update(exitDate=b["d"], exit=max(r["stop"], b["o"]), why="碰到停損")
                break
        if not r["exitDate"] and c < len(bars):
            r.update(exitDate=bars[c]["d"], exit=bars[c]["o"], why=WHY2 if c == x + POST_DAYS else WHYL if c == nent else WHY1)
        out.append(r)
    return out


def post_short(bars, pos, trades, pend, D1=None):
    """外資轉空出場後放空 1～POST_DAYS 天。回傳 {status, entryDate, entry, stop, nightStop, coverDate, close, cut, day1} 或 None。
    cut＝第 1 天外資大量回補、只放空 1 天；day1＝{date, chg, line, k}（第 1 天外資單日變化、門檻口數；資料還沒到＝None）。
    status：pending＝明天開盤放空；hold＝持有中；cover＝明天開盤回補；done＝今天開盤已回補；
    stopped＝今天盤中碰停損回補，或昨晚夜盤碰到緊急停損回補（night＝True）。"""
    last = len(bars) - 1
    if pos and any(p[0] == "exit" and "外資" in p[1] for p in pend):
        a = bars[last].get("atr")
        return {"status": "pending", "entryDate": None, "entry": None, "coverDate": None, "stopDist": round(swing.INIT_K * a) if a else None,
                "nightDist": round((swing.INIT_K + POST_NIGHT_K) * a) if a else None}
    runs = post_runs(bars, pos, trades, D1)
    if not runs:
        return None
    r = runs[-1]
    e = r["entry"]
    base = {"entryDate": r["entryDate"], "entry": e, "stop": r["stop"], "nightStop": r["nightStop"], "close": bars[last]["c"],
            "pct": round((e - bars[last]["c"]) / e * 100, 2), "cut": r["cut"],
            "day1": r["d1"] and {"date": r["entryDate"], "chg": round(r["d1"]["chg"]), "line": round(POST_CUT_K * r["d1"]["sd"]), "k": round(r["d1"]["k"], 2)}}
    if r["exitDate"]:
        if r["exitDate"] != bars[last]["d"]:
            return None
        return {**base, "status": "stopped" if "停損" in r["why"] else "done", "coverDate": r["exitDate"], "exit": r["exit"],
                "night": r["why"] == "夜盤緊急停損", "why": r["why"], "pct": round((e - r["exit"]) / e * 100, 2)}
    early = any(p[0] == "enter" for p in pend) and not pos
    if last < r["c"] - 1 and not early:
        return {**base, "status": "hold", "coverDate": None, "daysLeft": r["c"] - 1 - last}
    return {**base, "status": "cover", "coverDate": "next"}


def tx_daily(data_dir):
    """台指日K：data/tx_1d.csv（滾動保存）或 data/hist/tx_1d.csv 起始，再用 tx_15m.csv 日盤蓋過最近的日子。"""
    p = os.path.join(data_dir, "tx_1d.csv")
    rows = {}
    for src in (os.path.join(data_dir, "hist", "tx_1d.csv"), p):
        if os.path.exists(src):
            for r in csv.DictReader(open(src, encoding="utf-8")):
                rows[r["time"]] = [float(r["open"]), float(r["high"]), float(r["low"]), float(r["close"])]
    p15 = os.path.join(data_dir, "tx_15m.csv")
    for b in swing.daily_bars(p15):
        rows[b["d"]] = [b["o"], b["h"], b["l"], b["c"]]
    keep = sorted(rows)[-KEEP:]
    with open(p, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["time", "open", "high", "low", "close"])
        for d in keep:
            w.writerow([d] + rows[d])
    out = [{"d": d, "o": rows[d][0], "h": rows[d][1], "l": rows[d][2], "c": rows[d][3]} for d in keep]
    attach_night(out, night_bars(p15))
    return out


def night_bars(path):
    """tx_15m.csv 的夜盤 → {夜盤開始那天（15:00 那天的日期）: {o, h, l, first}}。凌晨 00:00～05:00 的 K 棒算前一天開始的夜盤。"""
    out = {}
    if not os.path.exists(path):
        return out
    for r in csv.DictReader(open(path, encoding="utf-8")):
        if r.get("session") != "night":
            continue
        t = r["time"]
        d0 = t[:10] if t[11:13] >= "15" else (date.fromisoformat(t[:10]) - timedelta(days=1)).isoformat()
        o, h, l = float(r["open"]), float(r["high"]), float(r["low"])
        n = out.get(d0)
        if n is None:
            out[d0] = {"o": o, "h": h, "l": l, "first": t}
        else:
            if t < n["first"]:
                n["o"], n["first"] = o, t
            n["h"], n["l"] = max(n["h"], h), min(n["l"], l)
    return out


def attach_night(bars, nights):
    """把夜盤掛到它所屬的交易日（夜盤開始那天之後的第一個日盤）：b["no"]／b["nh"]／b["nl"]。"""
    D = [b["d"] for b in bars]
    for d0, n in nights.items():
        j = bisect.bisect_right(D, d0)
        if j < len(bars):
            bars[j].update(no=n["o"], nh=n["h"], nl=n["l"])
    return bars


def add_ma(bars, n=60, key="ma"):
    for i, b in enumerate(bars):
        b[key] = sum(x["c"] for x in bars[i - n + 1:i + 1]) / n if i >= n - 1 else None
    return bars


def load_fair(data_dir):
    """tools/fair.py 的每日公道價（給頁面）；只帶最近 20 天走勢。"""
    try:
        f = json.load(open(os.path.join(data_dir, "fair.json"), encoding="utf-8"))
    except Exception:  # noqa
        return None
    f.pop("log", None)
    for k in ("hist", "y10Hist"):
        if k in f:
            f[k] = f[k][-20:]
    return f


def load_health(data_dir):
    """tools/health.py 的規則健康檢查，縮成頁面卡片要用的幾個數字（signals.json 每天要抄好幾次，越短越好）。
    health.py 在 signals.py 之後跑，算完會用 put_health 把新的一天補進 signals.json。"""
    try:
        h = json.load(open(os.path.join(data_dir, "health.json"), encoding="utf-8"))
        y, a = h["y1"], h["avg"]
        k = ("rule", "env", "sig", "par")
        return {"date": h["date"], "conf": round(h["conf"] * 100), "ago": h.get("ago"), "light": h["light"], "y1": [round(y[q]) for q in k], "avg": [round(a[q]) for q in k],
                "beat": round(y["beat"]), "rank": y["rank"], "weak": [w["key"] for w in h["weak"] if w["on"]], "behind": h.get("behind", 0),
                "live": h["liveSum"]["n"], "err": (h.get("err") or {}).get("day"), "mon": h.get("mon", [])}
    except Exception:  # noqa
        return None


def put_health(data_dir):
    p = os.path.join(data_dir, "signals.json")
    o = json.load(open(p, encoding="utf-8"))
    o["health"] = load_health(data_dir)
    with open(p + ".tmp", "w", encoding="utf-8") as f:
        json.dump(o, f, ensure_ascii=False, indent=1)
    os.replace(p + ".tmp", p)


# ---------- 規則模擬 ----------
def simulate(bars, events, side, k0=2.0, trail=3.0, start=None, sizes=None, topup=False, add=False, small=False, cut=None, boost=None):
    """events: {bar index: [(kind, why, signalDate)]}，kind=enter/exit，在該根開盤執行。
    side=+1 做多／−1 做空。topup＝半倉單補倉規則（只用在台指做多）：收盤時停損已移到成本以上、
    且收盤賺到 +1R（R＝2×ATR）、明天不出場 → 下一個開盤補到全倉（pos["top"]）。
    add＝補槓桿規則（只用在台指做多）：收盤賺錢、實際槓桿低於目標 9 成、明天不出場 → 下一個開盤補回目標（pos["adds"]，
    swing.want_add／retarget）。topup 或 add 開著時，部位帶 lev／n／eq／mk（swing.open_lev）。
    small＝小帳戶那一份：swing.SMALL_FROM 以後進場的單用 ×1.5、總槓桿最多 3.75 倍。
    cut(進場日)＝行情差成不成立（cut_at）：成立就只用 0.8 倍、不加大（pos["cut"]）。
    boost＝{日期: 外資期貨 z 最近 5 天加總}（只用在台指做多；run_rules 的 "boost"）：≥ swing.BOOST_SUM、這筆沒用過、明天不出場
    → 下一個開盤實際槓桿 ×1.5（pos["boost"]，swing.want_boost／boost；和補倉同一天就先補再加；進場的訊號日就夠高，一進場就用）。回傳 (pos, trades, pending)。"""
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
                       "why": why, "signalDate": sd, "size": (sizes or {}).get(sd, 1.0),
                       "gapA": round((e - bars[j - 1]["c"]) * side / a, 3)}   # 訊號日收盤 → 進場開盤的跳空（ATR）
                if topup or add:
                    k, mx = swing.entry_tier(b["d"], small, cut)
                    swing.open_lev(pos, swing.LEV * k, swing.RISK * k, mx=None if k == 1 else mx)
                    if k < 1:
                        pos["cut"] = True
                    if boost and (boost.get(bars[j - 1]["d"]) or 0) >= swing.BOOST_SUM:
                        pos["boostNext"] = bars[j - 1]["d"]
        if pos and pos.pop("topNext", None):
            pos["top"] = {"date": b["d"], "px": b["o"], "size": round(1.0 - pos["size"], 2)}
            swing.retarget(pos, b["o"], b["d"], "topup")
        if pos and pos.pop("addNext", None):
            swing.retarget(pos, b["o"], b["d"], "add")
        if pos and pos.pop("boostNext", None):
            swing.boost(pos, b["o"], b["d"])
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
        if pos:
            swing.mark(pos, b["c"])
        leaving = any(k == "exit" for k, _, _ in events.get(j + 1, []))
        if pos and topup and pos["size"] < 1 and "top" not in pos and (pos["stop"] - pos["entry"]) * side >= 0 \
                and (b["c"] - pos["entry"]) * side >= 2 * pos["atr0"] and not leaving:
            pos["topNext"] = b["d"]
        elif pos and add and not leaving and swing.want_add(pos, b["c"]):
            pos["addNext"] = b["d"]
        if pos and boost and not leaving and swing.want_boost(pos, boost.get(b["d"])) and not swing.boost_full(pos, b["c"], b["d"]):
            pos["boostNext"] = b["d"]
    pend = list(events.get(len(bars), []))   # 下一根（還沒發生）要執行的
    if pos and pos.get("topNext"):
        pend.append(("topup", f"半倉單停損已移到成本以上（{pos['stop']:,.0f} ≥ {pos['entry']:,.0f}）且收盤賺到 +{(bars[-1]['c'] - pos['entry']) * side / (2 * pos['atr0']):.1f}R → 補到全倉", pos["topNext"]))
    if pos and pos.get("addNext"):
        pend.append(("add", f"賺錢後實際槓桿掉到 {swing.eff_lev(pos):.2f} 倍，低於目標 {swing.target_lev(pos):.2f} 倍的 9 成 → 補回目標槓桿", pos["addNext"]))
    zs = (boost.get(bars[-1]["d"]) or 0) if boost and bars else 0
    if (pos and pos.get("boostNext")) or (not pos and zs >= swing.BOOST_SUM and any(p[0] == "enter" for p in pend)):
        pend.append(("boost", f"外資期貨 z 最近 {swing.BOOST_N} 天加總 {zs:+.2f} ≥ +{swing.BOOST_SUM:g} → 加到 {swing.BOOST_K:g} 倍", bars[-1]["d"]))
    return pos, trades, pend


def close(pos, d, px, why, side):
    pts = (px - pos["entry"]) * side
    R = pts / (2 * pos["atr0"])
    size = pos.get("size", 1.0)
    top = pos.get("top")
    addR = (px - top["px"]) * side / (2 * pos["atr0"]) if top else 0.0
    wR = swing.weighted_R(pos, px) if "n" in pos else R * size + addR * (top["size"] if top else 0)
    return {"entryDate": pos["entryDate"], "entry": pos["entry"], "exitDate": d, "exit": round(px, 2), "pts": round(pts, 2),
            "pct": round(pts / pos["entry"] * 100, 2), "R": round(R, 2), "why": why, "entryWhy": pos["why"],
            "size": size, "top": top, "adds": pos.get("adds", []), **({"cut": True} if pos.get("cut") else {}),
            "lev": round(swing.size_lev(pos["lev"], size, pos.get("mx")), 2) if "n" in pos else None, "wR": round(wR, 2), "gapA": pos.get("gapA")}


def wR_open(pos, price, side):
    """持倉中的未實現 R（口數加權，含補倉那部分）。"""
    if not pos:
        return 0.0
    if "n" in pos:
        return round(swing.weighted_R(pos, price), 2)
    r = (price - pos["entry"]) * side / (2 * pos["atr0"]) * pos.get("size", 1.0)
    if pos.get("top"):
        r += (price - pos["top"]["px"]) * side / (2 * pos["atr0"]) * pos["top"]["size"]
    return round(r, 2)


def map_events(D, items, rule):
    """items: [(date_key, kind, why, signalDate)]，rule: 'after' = 第一根 date > key。"""
    ev = {}
    for key, kind, why, sd in items:
        j = bisect.bisect_right(D, key)
        ev.setdefault(j, []).append((kind, why, sd))
    return ev


def run_rules(tx, sox, ZT, ZO, ZU, filt, D1=None):
    """從 LIVE_START（空手）照規則跑到最後一根。線上和回測（research/swing_2026_12/live_backtest.py）用同一份。
    tx／sox：日K（有 atr，tx 另有 ma）；ZT／ZO／ZU：外資期貨／外資選擇權／美國散戶 z；filt(日期)＝美股濾網；
    D1＝foreign.day_changes()，決定外資轉空後放空 1 天還是 2 天（不給就都 2 天，2026/12/23 以前的規則）。"""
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
    sizes, skipped, kept = {}, [], []
    for x in it:                       # 美股濾網：標普急跌不進場、費半弱減半
        f = filt(x[0])
        if f["skip"]:
            skipped.append({"date": x[0], "why": x[2], "filter": f["text"]})
        else:
            k = f.get("size", 0.5 if f["half"] else 1.0)
            if k != 1.0:
                sizes[x[0]] = k
                note = (f"；VIX {f['vix']:.1f} ≥ {usmkt.VIX_BOOST:g}，槓桿 ×{k:g}" if f.get("boost") else
                        "；台指在 200 日線下，最多半倉" if f.get("below200") else "；費半弱，口數減半")
                x = (x[0], x[1], x[2] + note, x[3])
            kept.append(x)
    it = kept + [(d, "exit", ft(z) + " ≤ −1.5", d) for d, z in ZT.items() if z <= -1.5 and live(d)]
    evL = map_events(Dtx, it, "after")
    bst = {d: s for d, s in ((d, swing.z_sum(ZT, Dtx[max(0, i - swing.BOOST_N + 1):i + 1])) for i, d in enumerate(Dtx)) if s is not None}      # 連買加大
    txL = simulate(tx, evL, +1, sizes=sizes, topup=True, add=True, boost=bst)
    runs = post_runs(tx, txL[0], txL[1], D1)
    longs = [(txL[0], txL[1]), (None, [r if r["exitDate"] else {**r, "exitDate": "9999", "why": ""} for r in runs])]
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
    evS = map_events(Dtx, it, "after")      # 有台指多單或外資轉空的空單時不進場；多單進場的同一個開盤回補
    for j in list(evS):
        if j < len(Dtx) and busy_open(Dtx[j], longs):
            evS[j] = [e for e in evS[j] if e[0] != "enter"]
    for t in txL[1] + ([txL[0]] if txL[0] else []):
        evS.setdefault(Dtx.index(t["entryDate"]), []).append(("exit", "台指做多進場", t["entryDate"]))
    nxt = len(Dtx)                          # 明天開盤
    if txL[0] or any(p[0] == "enter" for p in txL[2]) or (runs and not runs[-1]["exitDate"] and nxt < runs[-1]["c"]):
        evS[nxt] = [e for e in evS.get(nxt, []) if e[0] != "enter"]
    if not txL[0] and any(p[0] == "enter" for p in txL[2]):
        evS.setdefault(nxt, []).append(("exit", "台指做多進場", Dtx[-1]))
    txS = simulate(tx, evS, -1)

    return {"txL": txL, "soxL": soxL, "txS": txS, "runs": runs, "longs": longs, "skipped": skipped, "filt": filt, "evL": evL, "sizes": sizes, "boost": bst}


def build(data_dir, offline=False):
    log = {}
    tx = add_ma(swing.add_atr(tx_daily(data_dir)))
    sox, sox_rows = update_sox(data_dir, offline, log)
    spx_rows = usmkt.update(data_dir, "^GSPC", "spx_1d.csv", offline, log)
    vix_rows = usmkt.update(data_dir, "^VIX", "vix_1d.csv", offline, log)
    add_ma(tx, 200, "ma200")
    txm = {b["d"]: b for b in tx}
    tw_above = lambda d: bool(d in txm and txm[d]["ma"] and txm[d]["c"] > txm[d]["ma"])   # VIX 加大要台指在季線上
    tw_below200 = lambda d: bool(d in txm and txm[d]["ma200"] and txm[d]["c"] < txm[d]["ma200"])   # 200 日線下最多半倉
    filt = lambda d: usmkt.risk_filter(spx_rows, sox_rows, d, vix_rows, tw_above(d), tw_below200(d))
    fj = json.load(open(os.path.join(data_dir, "foreign.json"), encoding="utf-8"))
    # json 的 history 只有 20／30 天，進場超過一個月的單會找不到當初的訊號 → 用 csv 算全部日期
    ZT = {**foreign.z_all(os.path.join(data_dir, "foreign.csv")), **swing.z_by_date(fj)}
    oj = opt_foreign.load_json(data_dir)
    ZO = {**opt_foreign.z_all(os.path.join(data_dir, "opt_foreign.csv")), **opt_foreign.z_by_date(oj)}
    frows, orows = foreign.load(os.path.join(data_dir, "foreign.csv")), opt_foreign.load(os.path.join(data_dir, "opt_foreign.csv"))
    D1, nsd = foreign.day_changes(frows), foreign.next_sd(frows)
    net, seen = update_cftc(data_dir, offline, log)
    ZU = retail_z(weekly_cftc(net, seen))
    es = etf_state(update_etf(data_dir, offline, log, days={b["d"] for b in tx}))
    global LIVE_START
    live0, LIVE_START = LIVE_START, RULE_START
    try:
        R_ = run_rules(tx, sox, ZT, ZO, ZU, filt, D1)
        v8, txL = settle8(tx, R_, es)            # 行情差（0.8 倍）的狀態、照它縮小的多單；進出場和停損都一樣
        cut = lambda d: cut_at(v8, d)
        smL = simulate(tx, R_["evL"], +1, sizes=R_["sizes"], topup=True, add=True, small=True, cut=cut, boost=R_["boost"])   # 小帳戶那一份：進出場一樣，只有倍數和補口數不同
    finally:
        LIVE_START = live0
    soxL, txS, longs, skipped = R_["soxL"], R_["txS"], R_["longs"], R_["skipped"]

    zd = max(ZT) if ZT else None
    ud = max(ZU) if ZU else None
    ps = post_short(tx, *txL, D1)
    tw_pend = any(p[0] == "enter" for p in txL[2] if not txL[0]) or any(p[0] == "enter" for p in txS[2] if not txS[0]) \
        or bool(ps and ps["status"] == "pending")
    leaving = lambda sy: any(p[0] == "exit" for p in sy[2])
    tw_next = bool(txL[0]) or bool(txS[0] and not leaving(txS)) or bool(ps and ps["status"] == "hold")
    us_pend = any(p[0] == "enter" for p in soxL[2] if not soxL[0])
    us_next = bool(soxL[0] and not leaving(soxL))
    t, s = tx[-1], sox[-1]
    if date.today().year > mktdays.YEAR or (date.today().year == mktdays.YEAR and date.today().month == 12):
        log["holidays"] = f"休市日只到 {mktdays.YEAR} 年，要補 tools/mktdays.py"
    out = {
        "updated": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "liveStart": LIVE_START, "ruleStart": RULE_START, "log": log,
        "tx": {"date": t["d"], "close": t["c"], "atr": round(t["atr"], 1), "ma60": round(t["ma"], 1), "ma200": t.get("ma200") and round(t["ma200"], 1)},
        "postK": POST_K, "postNightK": POST_NIGHT_K, "postDays": POST_DAYS, "postCutK": POST_CUT_K, "maxLev": swing.MAX_LEV,
        "small": {"cap": swing.SMALL_CAP, "k": swing.SMALL_K, "max": swing.SMALL_MAX, "from": swing.SMALL_FROM},      # 小帳戶加大：頁面用看的人自己的淨值判斷
        # 連買加大：now＝最後一個交易日的 z 加總（外資資料還沒到＝None），hits＝近 90 天加總達標的日子（頁面算使用者自己的單用）
        "boost": {"n": swing.BOOST_N, "sum": swing.BOOST_SUM, "k": swing.BOOST_K, "min": swing.BOOST_MIN, "from": BOOST_FROM, "date": t["d"], "now": R_["boost"].get(t["d"]),
                  "hits": [b["d"] for b in tx[-90:] if (R_["boost"].get(b["d"]) or 0) >= swing.BOOST_SUM]},
        "sox": {"date": s["d"], "close": s["c"], "atr": round(s["atr"], 2)},
        "foreign": {"date": zd, "z": round(ZT[zd], 2) if zd else None, "hist": [[d, round(ZT[d], 2)] for d in sorted(ZT)[-10:]],
                    # 近 90 個交易日 z 到過 ±1.5 的日子：頁面和 mypos.py 用來看使用者自己的單進場後有沒有到過出場線（2026/12/31 起）
                    "ext": [[d, round(ZT[d], 2)] for d in sorted(ZT) if d >= tx[-90:][0]["d"] and abs(round(ZT[d], 2)) >= 1.5]},
        # 外資單日變化（放空第 1 天收盤後看）：rows＝[日期, 單日變化, 門檻口數, 有沒有超過]；next＝下一個交易日的門檻口數
        "foreignDay": {"rows": [[d, round(D1[d]["chg"]), round(POST_CUT_K * D1[d]["sd"]), int(D1[d]["k"] > POST_CUT_K)] for d in sorted(D1)[-10:]], "next": nsd and round(POST_CUT_K * nsd)},
        "optForeign": {"date": oj.get("date"), "z": oj.get("z"), "net": oj.get("net"), "text": oj.get("text"),
                       "hist": [[d, round(ZO[d], 2)] for d in sorted(ZO)[-10:]]},
        "retail": {"report": ud, "latest": max(net) if net else None, "release": release(ud) if ud else None, "z": round(ZU[ud], 2) if ud else None,
                   "hist": [[d, round(ZU[d], 2)] for d in sorted(ZU)[-8:]], "next": next_retail(net, seen, ZU)},
        "systems": {},
        "etf": es and es[-1]["ma"] and {"date": es[-1]["d"], "close": round(es[-1]["c"], 2), "ma60": round(es[-1]["ma"] * es[-1]["c"] / es[-1]["a"], 2),
                                         "gap": round(es[-1]["gap"], 2), "above": es[-1]["above"]},
        "postShort": ps,
        "usFilter": filt(t["d"]),      # 最後一個訊號日（tx.date）用的；明天要執行的單看這個
        # 下一個訊號日的預覽：最新的美股收盤＋最新的台指收盤（頁面「下一個進場訊號」用）
        "usNext": usmkt.risk_filter(spx_rows, sox_rows, usmkt.next_signal_day(t["d"], spx_rows, sox_rows, vix_rows), vix_rows, tw_above(t["d"]), tw_below200(t["d"])),
        "sleeves": {"tw": sleeve(es, longs + [(txS[0], txS[1])], tw_pend, tw_next, tx), "us": sleeve(es, [(soxL[0], soxL[1])], us_pend, us_next, tx)},
        "hol": mktdays.upcoming(t["d"]),
        "txBars": [[b["d"], b["h"], b["l"], b["c"], round(b["atr"], 1) if b["atr"] else None, b["o"]] for b in tx[-90:]],      # 開盤放最後一欄：z 到出場線的單是開盤出場
        "fair": load_fair(data_dir),
        "health": load_health(data_dir),
    }
    try:                               # 空手日的早盤跳空單：下一個交易日的門檻、最近的單、實戰成績
        out["gap10"] = gap10.section(data_dir, tx, lambda d: busy_open(d, longs + [(txS[0], txS[1])]), out)
    except Exception as e:  # noqa
        out["gap10"] = None
        log["gap10"] = "ERR " + repr(e)[:150]
    try:                               # 空手晚上的美股開盤順勢單：今晚做不做、最近的單、實戰成績
        sysm = longs + [(txS[0], txS[1])]
        w_ = dict(sleeve_path(es, sysm, tx)) if es else {}
        out["night"] = night.section(data_dir, tx, lambda e, d: night_free(e, d, sysm, w_), out)
    except Exception as e:  # noqa
        out["night"] = None
        log["night"] = "ERR " + repr(e)[:150]
    acct = rule_equity(tx, txL, R_["runs"], txS, es, cut=cut)
    a2 = rule_equity(tx, smL, R_["runs"], txS, es, small=True, cut=cut)      # 帳戶低於 100 萬（1.5 倍）的規則帳戶：檢查線、暫停線看自己這一份
    acct["small"] = {k: a2[k] for k in ("eq", "peak", "dd", "maxDD")}
    out["ruleAccount"] = acct
    out["lev8"] = v8
    try:                               # 外資 z 分三份、避險三腳：2026/12/28 起停用（swing.SPLIT）；None＝頁面不分份、不顯示那張卡
        out["spread"] = spread.section(data_dir, sys.modules[__name__], tx, sox, frows, orows, ZU, filt, D1, es, cut, offline, log) if swing.SPLIT else None
    except Exception as e:  # noqa
        out["spread"] = None
        log["spread"] = "ERR " + repr(e)[:150]
    for key, (pos, trades, pend), bars, side in (("txLong", txL, tx, 1), ("soxLong", soxL, sox, 1), ("txShort", txS, tx, -1)):
        out["systems"][key] = describe(key, pos, trades, pend, bars, side, out, acct if key == "txLong" else None)
    out["systems"]["txLong"]["skipped"] = skipped[-5:]
    if smL[0] and out["systems"]["txLong"]["lev"]:
        out["systems"]["txLong"]["lev"]["small"] = {**lev_state(smL[0]), "add": any(p[0] == "add" for p in smL[2]), "boostNext": any(p[0] == "boost" for p in smL[2])}
    if skipped and skipped[-1]["date"] == t["d"] and out["systems"]["txLong"]["status"] in ("flat", "near"):
        out["systems"]["txLong"]["near"].insert(0, f"{skipped[-1]['why']}，但{skipped[-1]['filter']}")
    return out


# 回測（2018/8～2026/12，台指做空 2011/6～）的最大累積回檔（R）與最長連虧：實戰追蹤的警戒線用
# （2026/12/19 用 run_rules 重跑（含 VIX 加大、季線條件）：research 分支 research/swing_2026_12/live_us.py；R＝全倉停損一次，半倉、VIX 加大、補倉、補槓桿都算進去）
# 2026/12/20 多單總槓桿上限 3 倍後重算：台指做多 avgR 1.00→0.93；acctDD＝40 萬台灣帳戶回測最大回檔（%）
# 2026/12/23 延到 12/22 重算（page_texts.py）：台指做多 68 筆 avgR 0.92，其他不變
# 2026/12/30 加上連買加大後重算：台指做多 avgR 0.92→0.98（小帳戶 0.95），最大回檔、連虧不變
HIST = {"txLong": {"dd": 1.83, "streak": 5, "avgR": 0.98, "perYear": 8.0, "acctDD": -21.2, "acctDDS": -26.0},
        "soxLong": {"dd": 4.35, "streak": 7, "avgR": 0.54, "perYear": 8.4},
        "txShort": {"dd": 2.0, "streak": 2, "avgR": 0.67, "perYear": 0.8}}
HALF_K, STOP_K, MIN_LINE, FAIL_N = 1.25, 1.6, (3.0, 4.0), 25
ACCT_CHECK, ACCT_STOP = -0.25, -0.35   # 台指做多：台灣帳戶規則淨值從高點回檔 −25% 提醒、−35% 暫停（2026/12/20 起）
# 帳戶低於 100 萬（1.5 倍）看自己那一份的規則帳戶（2026/12/25 起；以前看標準倍數，等它 −35% 時 1.5 倍的帳戶已經 −43%）。暫停線一樣 −35%、檢查線改 −30%：
# 真實訊號 81 組鄰近參數平均 109 年才誤停一次、10 年檢查一次；訊號沒用時 3.2 年就會停、2 年檢查一次（檢查線用 −25% 的話，訊號有用也每 3 年亮一次）。
# 研究：research/swing_2026_12/flat_night/pause_small.py、pause_small2.py。
ACCT_CHECK_S = -0.30
ACCT_REARM = 0.05                      # 推播過以後，要回升到比那條線淺 5 個百分點才算解除（在線附近來回不重複推）
# 「行情差」（2026/12/24 起提醒、12/25 起是正式規則）：規則帳戶收盤淨值從最高點回檔 ≥15% → 下一筆進場起只用 0.8 倍，小帳戶的 1.5 倍也先關掉；
# 回到 5% 以內 → 恢復。抱著的單、0050、當沖單和夜盤單不變。
# 研究：research/swing_2026_12/regime/（看市場的 26 種標準都沒有比「不分時機、少一樣多」好，只有看帳戶回檔有用）、research/swing_2026_12/flat_night/（先關掉加大）。
CUT_K, CUT_ON, CUT_OFF = swing.CUT_K, -0.15, -0.05
RETAIL_LEV = (1.25, 0.075)             # 美國散戶放空：做多全倉的一半（槓桿上限, 停損一次最多虧）
# 開盤跳空（訊號日日盤收盤 → 進場開盤，單位 ATR20，做多＝往上跳為正）：2018/8～2026/12 台指做多 68 筆平均 +0.10、標準差 0.63。
# 跳空大的單後來不會比較差，所以單筆跳空大不是問題；要看的是「近幾筆平均跳空明顯變大、同時進場後報酬變差」＝訊號被別人先做了。
GAP_HIST = {"txLong": {"mean": 0.10, "sd": 0.63, "n": 68}}
GAP_MIN_N, GAP_LAST = 4, 8


def track(key, pos, trades, bar, side, acct=None):
    """實戰追蹤：從 LIVE_START 起照規則的累積 R（含持倉中未實現）、回檔、連虧與燈號。
    acct（只有台指做多）＝rule_equity 的台灣帳戶規則淨值：回檔線改看帳戶 %（ACCT_CHECK／ACCT_STOP），不看累積 R。
    acct["small"]＝帳戶低於 100 萬（1.5 倍）那一份的淨值：檢查線 ACCT_CHECK_S、暫停線一樣，放在 small（頁面照看的人的帳戶選）。"""
    h = HIST[key]
    half = -max(MIN_LINE[0], round(HALF_K * h["dd"], 1))
    stop = -max(MIN_LINE[1], round(STOP_K * h["dd"], 1))
    cum = peak = dd = 0.0
    streak = maxst = 0
    for t in trades:
        cum += t.get("wR", t["R"] * t.get("size", 1.0)); peak = max(peak, cum); dd = min(dd, cum - peak)
        streak = streak + 1 if t["R"] < 0 else 0
        maxst = max(maxst, streak)
    openR = wR_open(pos, bar["c"], side)
    now = cum + openR
    cur = now - max(peak, now)
    n = len(trades)
    avg = cum / n if n else None
    def judge(ac, check=ACCT_CHECK):
        if n >= FAIL_N and avg is not None and avg <= 0:
            return "fail", f"{n} 筆平均 {avg:+.2f}R ≤ 0：規則可能已失效，停止並重新檢查"
        if ac is not None and ac["dd"] <= ACCT_STOP:
            return "stop", f"台灣帳戶照規則從高點回檔 {ac['dd'] * 100:.1f}%，超過暫停線 {ACCT_STOP * 100:.0f}%：先暫停，重新檢查"
        if ac is not None and ac["dd"] <= check:
            return "check", f"台灣帳戶照規則從高點回檔 {ac['dd'] * 100:.1f}%，超過警戒線 {check * 100:.0f}%：照常做，但檢查最近幾筆有沒有照規則"
        if ac is None and cur <= stop:
            return "stop", f"累積回檔 {cur:+.1f}R，超過暫停線 {stop}R：先暫停，重新檢查"
        if ac is None and cur <= half:
            return "check", f"累積回檔 {cur:+.1f}R，超過警戒線 {half}R：照常做，但檢查最近幾筆有沒有照規則"
        if streak > max(h["streak"], 4):
            return "check", f"連虧 {streak} 筆，超過回測最長 {max(h['streak'], 4)} 筆：照常做，但檢查最近幾筆有沒有照規則"
        return "ok", "正常，照規則做"

    level, text = judge(acct)
    out = {"n": n, "wins": sum(1 for t in trades if t["R"] > 0), "cumR": round(cum, 2), "openR": openR, "nowR": round(now, 2),
           "ddR": round(cur, 2), "maxDD": round(min(dd, cur), 2), "streak": streak, "maxStreak": maxst,
           "avgR": round(avg, 2) if avg is not None else None, "halfLine": half, "stopLine": stop, "level": level, "text": text,
           "hist": h}
    if acct is not None:
        out.update(mode="acct", acct={k: v for k, v in acct.items() if k != "small"}, checkPct=round(ACCT_CHECK * 100), stopPct=round(ACCT_STOP * 100))
        if acct.get("small"):
            lv, tx_ = judge(acct["small"], ACCT_CHECK_S)
            out["small"] = {"level": lv, "text": tx_, "acct": acct["small"], "checkPct": round(ACCT_CHECK_S * 100), "stopPct": round(ACCT_STOP * 100)}
    return out


def rule_equity(tx, txL, runs, txS, es, live8=False, small=False, cut=None, path=None):
    """台灣帳戶照規則的淨值（LIVE_START 起＝1，理想部位不取整數、不含成本）：台指做多（目標槓桿、補倉、補口數）、
    外資轉空後放空 1～2 天（全倉目標槓桿 × POST_K）、台指做空（做多的一半）、0050（sleeve_path 的權重）。只算 LIVE_START 以後進場的單。
    回傳 {start, date, eq, peak, dd, maxDD, days}；dd／maxDD 是從高點的回檔比例（負數）。
    倍數照每筆進場時的規則（swing.entry_tier）：small＝帳戶低於 100 萬那一份（多單、外資轉空後放空 ×1.5；txL 也要給 small 那一份）；
    cut(進場日)＝行情差成不成立（×0.8、不加大；0050 不變）。live8＝成不成立用這條淨值自己算（lev8_state 用），另外回傳 on、spans 等。
    path＝給一個 list 就把每天的 (日期, 淨值) 放進去。"""
    longs = [t for t in txL[1] + ([txL[0]] if txL[0] else []) if t["entryDate"] >= LIVE_START]
    shorts = [dict(r, kind="post") for r in runs if r["entryDate"] >= LIVE_START]
    shorts += [dict(t, kind="retail") for t in txS[1] + ([txS[0]] if txS[0] else []) if t["entryDate"] >= LIVE_START]
    etf = dict(sleeve_path(es, [(txL[0], txL[1]), (None, [r if r["exitDate"] else {**r, "exitDate": "9999", "why": ""} for r in runs]),
                                (txS[0], txS[1])], tx)) if es else {}
    ea = {b["d"]: b["a"] for b in es or []}
    ed = sorted(ea)
    eq = peak = 1.0
    mdd = 0.0
    u = v = 0.0          # 多單／空單：每 1 點的損益（以淨值計）
    L = S = None
    n = 0
    bad, spans, kL = False, [], 1.0      # 行情差：現在成不成立、[成立那天, 恢復那天]；手上多單的倍數
    is_cut = (lambda d: bad) if live8 else cut
    top_d = low_d = None
    low = 0.0
    for i in range(1, len(tx)):
        b, pc = tx[i], tx[i - 1]["c"]
        d = b["d"]
        if d < LIVE_START:
            continue
        n += 1
        if S and S.get("exitDate") == d and S.get("why") == "夜盤緊急停損":
            eq -= v * (S["exit"] - pc); S, v = None, 0.0
        eq += u * (b["o"] - pc) - v * (b["o"] - pc)
        if L and L.get("exitDate") == d and "停損" not in L.get("why", ""):
            L, u = None, 0.0
        if S and S.get("exitDate") == d and "停損" not in (S.get("why") or ""):
            S, v = None, 0.0
        if not L:
            t = next((t for t in longs if t["entryDate"] == d), None)
            if t:
                L = t
                kL, mx = swing.entry_tier(d, small, is_cut)
                u = eq * swing.size_lev(swing.lev_cap(b["o"], tx[i - 1]["atr"], swing.LEV * kL, swing.RISK * kL), t.get("size", 1.0), mx) / b["o"]
        if L:
            for a in L.get("adds", []):
                if a["date"] == d:       # live8 第一輪的 txL 還沒照行情差縮小：先換算（settle8 會重算到一致）
                    u = max(u, eq * a["to"] * (kL / (swing.CUT_K if L.get("cut") else 1.0) if live8 else 1.0) / a["px"])
        if not S:
            t = next((t for t in shorts if t["entryDate"] == d), None)
            if t and tx[i - 1]["atr"]:
                S = t
                k, mx = swing.entry_tier(d, small, is_cut)
                if t["kind"] == "post":
                    lv = swing.lev_cap(b["o"], tx[i - 1]["atr"], swing.LEV * k, swing.RISK * k) * POST_K
                    lv = min(lv, mx) if k > 1 else lv
                else:
                    lv = swing.lev_cap(b["o"], tx[i - 1]["atr"], *RETAIL_LEV) * min(k, 1.0)      # 美國散戶放空：不加大，行情差時 ×0.8
                v = eq * lv / b["o"]
        if L and L.get("exitDate") == d:
            eq += u * (L["exit"] - b["o"]); L, u = None, 0.0
        if S and S.get("exitDate") == d and "停損" in (S.get("why") or ""):
            eq -= v * (S["exit"] - b["o"]); S, v = None, 0.0
        eq += u * (b["c"] - b["o"]) - v * (b["c"] - b["o"])
        w = etf.get(d, 0.0)
        if w and d in ea:
            k = bisect.bisect_left(ed, d)
            if k:
                eq *= 1 + w * (ea[d] / ea[ed[k - 1]] - 1)
        if path is not None:
            path.append((d, eq))
        if eq >= peak:
            top_d, low, low_d = d, 0.0, None
        peak = max(peak, eq)
        dd = eq / peak - 1
        mdd = min(mdd, dd)
        if dd < low:
            low, low_d = dd, d
        if live8 and not bad and dd <= CUT_ON:
            bad = True; spans.append([d, None])
        elif live8 and bad and dd >= CUT_OFF:
            bad = False; spans[-1][1] = d
    out = {"start": LIVE_START, "date": tx[-1]["d"], "eq": round(eq, 4), "peak": round(peak, 4), "dd": round(eq / peak - 1, 4),
           "maxDD": round(mdd, 4), "days": n}
    if live8:
        held = bool(etf) and list(etf.values())[-1] > 0
        out.update(on=bad, spans=spans, peakDate=top_d or LIVE_START, low=round(low, 4), lowDate=low_d, k=CUT_K, onAt=round(CUT_ON * 100), offAt=round(CUT_OFF * 100),
                   wait=bool(held and not L and not S and es[-1]["d"] < tx[-1]["d"]))      # 抱著 0050、今天的收盤還沒到 → 先不推播
    return out


def lev8_state(tx, txL, runs, txS, es):
    """「行情差」的狀態：從 RULE_START 起照規則做的帳戶（標準倍數；行情差時進場的也照 0.8 倍算）。signals.json 的 lev8。"""
    global LIVE_START
    live0, LIVE_START = LIVE_START, RULE_START
    try:
        a = rule_equity(tx, txL, runs, txS, es, live8=True)
    finally:
        LIVE_START = live0
    return {k: a[k] for k in ("on", "k", "dd", "date", "start", "peakDate", "low", "lowDate", "onAt", "offAt", "spans", "wait")}


def settle8(tx, R, es):
    """行情差的狀態＋照它縮小的多單：(lev8, txL)。每筆的倍數只看進場前的收盤，所以從前面一筆一筆重算，幾輪就不再變。R＝run_rules()。"""
    v, L = None, R["txL"]
    for _ in range(30):
        w = lev8_state(tx, L, R["runs"], R["txS"], es)
        if v and w["spans"] == v["spans"]:
            return w, L
        v = w
        if not v["spans"]:
            return v, L
        L = simulate(tx, R["evL"], +1, start=RULE_START, sizes=R["sizes"], topup=True, add=True, cut=lambda d: cut_at(v, d), boost=R.get("boost"))
    return v, L


def cut_at(lev8, entry_date):
    """entry_date 開盤進場的單是不是行情差（0.8 倍）＝前一個收盤時標準成不成立。頁面的 cutAt() 同一套。"""
    return any(a < entry_date and (b is None or entry_date <= b) for a, b in (lev8 or {}).get("spans", []))


def gap_watch(key, pos, trades):
    """開盤跳空監測（搶跑）：最近 GAP_LAST 筆實戰進場的平均跳空，和回測平均比。"""
    h = GAP_HIST.get(key)
    if not h:
        return None
    rows = [{"date": t["entryDate"], "gapA": t["gapA"], "wR": t.get("wR")} for t in trades if t.get("gapA") is not None]
    if pos and pos.get("gapA") is not None:
        rows.append({"date": pos["entryDate"], "gapA": pos["gapA"], "wR": None})
    last = rows[-GAP_LAST:]
    n = len(last)
    avg = sum(r["gapA"] for r in last) / n if n else None
    line = round(h["mean"] + 2 * h["sd"] / n ** 0.5, 2) if n else None
    done = [r["wR"] for r in last if r["wR"] is not None]
    if n < GAP_MIN_N:
        level, text = "wait", f"實戰 {n} 筆，滿 {GAP_MIN_N} 筆才判斷（回測平均跳空 {h['mean']:+.2f} ATR）"
    elif avg > line and done and sum(done) / len(done) < HIST[key]["avgR"] / 2:
        level, text = "warn", f"近 {n} 筆平均跳空 {avg:+.2f} ATR，高於警戒 {line:+.2f}，且進場後平均只有 {sum(done) / len(done):+.2f}R：訊號可能被搶跑，先減半觀察"
    elif avg > line:
        level, text = "watch", f"近 {n} 筆平均跳空 {avg:+.2f} ATR，高於警戒 {line:+.2f}；進場後報酬還正常，繼續觀察"
    else:
        level, text = "ok", f"近 {n} 筆平均跳空 {avg:+.2f} ATR（回測 {h['mean']:+.2f}，警戒 {line:+.2f}）：沒有被搶跑的跡象"
    return {"n": n, "avg": round(avg, 3) if avg is not None else None, "line": line, "hist": h, "level": level, "text": text,
            "rows": last}


def describe(key, pos, trades, pend, bars, side, o, acct=None):
    b = bars[-1]
    zt, zu = o["foreign"]["z"], o["retail"]["z"]
    enter = next((p for p in pend if p[0] == "enter"), None) if not pos else None
    exit_ = next((p for p in pend if p[0] == "exit"), None) if pos else None
    top = next((p for p in pend if p[0] in ("topup", "add", "boost")), None) if pos and not exit_ else None
    bst = next((p for p in pend if p[0] == "boost"), None) if enter or top else None      # 連買加大：單獨、和補倉補口數一起、或一進場就用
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
    status = "exit" if exit_ else top[0] if top else "hold" if pos else "enter" if enter else "near" if near else "flat"
    pe = enter or exit_ or top
    lv = None
    if pos and "n" in pos:
        lv = lev_state(pos)
    return {"status": status, "pos": pos, "lev": lv, "pending": pe and {"action": pe[0], "why": pe[1] + (f"；{bst[1]}" if bst and pe is not bst else ""), "signalDate": pe[2], **({"boost": True} if bst else {})},
            "near": near, "trades": trades[-10:],
            "lastClosed": trades[-1] if trades and trades[-1]["exitDate"] == b["d"] else None,
            "track": track(key, *live_part(pos, trades), b, side, acct), "gap": gap_watch(key, *live_part(pos, trades))}


def lev_state(pos):
    """部位現在的槓桿（理想部位）：實際、目標、全倉目標、補口數和補滿的價位。"""
    ap = swing.add_price(pos)
    return {"eff": round(swing.eff_lev(pos), 3), "target": round(swing.target_lev(pos), 3), "full": round(pos["lev"], 3),
            "addPrice": round(ap) if ap else None, "topPrice": round(pos["entry"] + 2 * pos["atr0"]) if pos["size"] < 1 and "top" not in pos else None,
            "growth": round(pos["eq"], 4), "boost": pos.get("boost"), "boostTo": round(swing.boost_lev(pos), 3)}      # boost＝連買加大用過了沒；boostTo＝加大後的實際槓桿


def live_part(pos, trades):
    """實戰追蹤只算 LIVE_START 以後進場的單。"""
    return (pos if pos and pos["entryDate"] >= LIVE_START else None), [t for t in trades if t["entryDate"] >= LIVE_START]


NAMES = {"txLong": "台指做多", "soxLong": "費半兩倍做多", "txShort": "台指做空"}
WHEN = {"txLong": "明天日盤 08:45 開盤", "soxLong": "下一個美股交易日開盤（台北晚上）", "txShort": "下一個日盤 08:45 開盤"}


us_open_tpe = mktdays.us_open_tpe      # 美股開盤的台北時間（21:30／22:30）


def us_when(sig):
    """訊號日（台股日期）→ 執行的美股日：訊號日之後的下一個美股交易日；回傳「M/D（週）台北 HH:MM」。"""
    x = mktdays.next_day(sig, "US")
    return f"{mktdays.md(x)}台北 {us_open_tpe(x)} 美股開盤"


def us_tonight(d):
    """台股日期 d 收盤後決定的 EWT：當晚美股開盤；當天美股休市就順延。"""
    if mktdays.is_open(d, "US"):
        return f"今晚台北 {us_open_tpe(d)} 美股開盤"
    return us_when(d)


def now_tpe():
    return datetime.now(timezone(timedelta(hours=8)))


def cover_late(d, now=None):
    """資料日 d 的下一個 08:45 開盤過了沒（扣掉週末和休市日）：""＝還沒；"now"＝過了、日盤還在走；"next"＝那個日盤也收了。"""
    n, x = (now or now_tpe()).strftime("%Y-%m-%d %H:%M"), mktdays.next_day(d)
    return "" if n < f"{x} 08:45" else "now" if n < f"{x} 13:45" else "next"


def is_cut(out):
    """下一筆進場是不是行情差（0.8 倍、不加大）。"""
    return bool((out.get("lev8") or {}).get("on"))


def qty(out, capital, kind="long", cut=None):
    """下一筆的口數文字：kind＝long（照 usFilter 的倍數）／full（全倉）／post（外資轉空後放空）／retail（美國散戶放空）。
    cut＝行情差（不給就看現在的狀態）。資金一律用整個帳戶（swing.share；SPLIT 開著時才分三份）。"""
    tx, cut = out["tx"], is_cut(out) if cut is None else cut
    c, a = tx["close"], tx["atr"]
    if kind == "retail":
        q = retail_lots(capital, c, a, cut)
        return f"微台 {q} 口" if q else "資金太少，這次不做"
    part = swing.share(capital)
    if kind == "post":
        lv = swing.post_lev(c, a, capital, POST_K, cut)
        q = swing.split(part, c, lv)["micro"]
        return f"微台 {q} 口" if q else f"00632R 約 {part * min(lv, 1.0) / 10000:,.1f} 萬元（不夠 1 口微台）"
    size = ((out.get("usFilter") or {}).get("size") or 1.0) if kind == "long" else 1.0
    if kind == "long" and (out["systems"]["txLong"].get("pending") or {}).get("boost"):
        size *= swing.BOOST_K                          # 連買加大：一進場就 ×1.5（總槓桿上限在 long_lev 裡）
    return swing.lots_text(swing.split(part, c, swing.long_lev(c, a, capital, size, cut=cut)))


def retail_lots(capital, close, atr, cut=False):
    """美國散戶放空的口數：做多全倉的一半（RETAIL_LEV），行情差時 ×0.8；不夠 1 口但停損一次不到資金 15% 就做 1 口。頁面的 retailQ() 同一套。"""
    lv = swing.lev_cap(close, atr, *RETAIL_LEV) * (CUT_K if cut else 1.0)
    q = int(capital * lv / (close * swing.MULT) + 1e-9)
    return 1 if not q and swing.INIT_K * atr * swing.MULT <= 0.15 * capital else q


def lev8_msg(out, capital):
    """行情差開始／恢復的推播內容（標題, 內文）。口數已經照新的倍數算好，不用自己再打折。"""
    v = out["lev8"]
    m = lambda d: f"{int(d[5:7])}/{int(d[8:10])}"
    ps, L = out.get("postShort"), out["systems"]["txLong"]
    nxt = ("long", "做多") if (L.get("pending") or {}).get("action") == "enter" else ("post", "放空") if ps and ps["status"] == "pending" else None
    sm = swing.is_small(capital)
    norm = f" {swing.SMALL_K:g} 倍" if sm else "平常的口數"
    if v["on"]:
        t = f"台指｜行情差：下一筆進場起只用 {CUT_K:g} 倍"
        b = [f"規則帳戶（標準倍數）離最高點（{m(v['peakDate'])}）{v['dd'] * 100:.1f}%，超過 {v['onAt']}% 的標準"]
        if sm:
            b.append(f"小帳戶的 {swing.SMALL_K:g} 倍也先關掉")
        b.append(f"明天 08:45 {nxt[1]}那筆：{qty(out, capital, nxt[0], True)}（本來 {qty(out, capital, nxt[0], False)}）" if nxt else
                 f"照今天收盤，全倉是 {qty(out, capital, 'full', True)}（本來 {qty(out, capital, 'full', False)}）。之後的推播和頁面都已經算好")
        b.append(f"已經抱著的單和 0050 不用動。回到離最高點 {-v['offAt']}% 以內就恢復，會再通知")
    else:
        t = f"台指｜恢復{norm}"
        b = [f"規則帳戶（標準倍數）離最高點剩 {-v['dd'] * 100:.1f}%，回到 {-v['offAt']}% 以內"]
        b.append(f"明天 08:45 {nxt[1]}那筆：{qty(out, capital, nxt[0], False)}" if nxt else f"之後進場的單恢復{norm}")
        b.append(f"{CUT_K:g} 倍時進場、還抱著的單不用動")
    return t, "\n".join(b + [f"（資金以 {capital / 10000:,.0f} 萬算）"])


def acct_of(out, capital):
    """這個資金要看的規則帳戶：低於 100 萬看 1.5 倍那一份，其他看標準倍數。"""
    a = out["ruleAccount"]
    return {**a, **a["small"]} if swing.is_small(capital) and a.get("small") else a


def acct_key(capital):
    """signals_state.json 裡這個資金的級數放在哪（標準倍數和小帳戶兩份都記，看不出真的資金）。"""
    return "acctS" if swing.is_small(capital) else "acct"


def paused(data_dir, capital):
    """這個資金的規則帳戶是不是暫停中（超過暫停線、還沒解除）：swing.py、gap10.py、night.py 用。"""
    try:
        return json.load(open(os.path.join(data_dir, "signals_state.json"), encoding="utf-8")).get(acct_key(capital)) == 2
    except Exception:  # noqa
        return False


SRF_UNIT = 1000        # 小型 0050 期貨（期交所代號 SRF）一口＝0050 的 1,000 股


def srf_lots(capital, w, px):
    """抱 0050 改用小型 0050 期貨（2026/12/25 起）：口數＝帳戶 × 比例 ÷ 一口契約值，四捨五入。頁面的 srf() 同一套。"""
    return int(capital * w / (px * SRF_UNIT) + 0.5) if px else 0


def srf_text(capital, w, px):
    q = srf_lots(capital, w, px)
    return f"小型 0050 期貨 {q} 口" if q else f"0050 零股約 {capital * w / 10000:,.1f} 萬元（不夠 1 口小型 0050 期貨）"


def acct_level(dd, was=0, check=ACCT_CHECK):
    """規則帳戶回檔到第幾級：0 正常、1 檢查（−25%；1.5 倍那一份 −30%）、2 暫停（−35%）。was＝上次的級數，要多回升 ACCT_REARM 才降級。"""
    lv = lambda x: 2 if dd <= ACCT_STOP + x + 1e-9 else 1 if dd <= check + x + 1e-9 else 0
    return max(lv(0), min(was, lv(ACCT_REARM)))


def acct_msg(out, lv, capital=0):
    """規則帳戶掉到檢查線／暫停線的推播內容（標題, 內文）。capital 決定看哪一份（acct_of）。"""
    a, h, sm = acct_of(out, capital), out.get("health") or {}, swing.is_small(capital) and bool(out["ruleAccount"].get("small"))
    m = lambda d: f"{int(d[5:7])}/{int(d[8:10])}"
    lamp = {"green": "綠燈", "yellow": "黃燈", "red": "紅燈"}.get(h.get("light"))
    hp = f"現在 {h['conf']}%，{lamp}（{m(h['date'])}）" if lamp else "看頁面的「規則健康檢查」"
    top = f"照規則做的帳戶（{m(a['start'])} 起算{f'，用你的 {swing.SMALL_K:g} 倍' if sm else ''}）從最高點掉了 {-a['dd'] * 100:.1f}%，"
    if lv == 2:
        ps, L, H = out.get("postShort"), out["systems"]["txLong"], out["systems"]["txShort"]
        nxt = any((x.get("pending") or {}).get("action") == "enter" for x in (L, H)) or bool(ps and ps["status"] == "pending")
        return f"台指｜規則帳戶掉 {-ACCT_STOP * 100:.0f}%，先暫停", "\n".join(
            [top + f"超過 {-ACCT_STOP * 100:.0f}% 的暫停線",
             "新的進場先不要做" + ("，下一個開盤要進場的那筆也是" if nxt else "") + "。手上還有單的話，停損照掛、該出場就出場",
             f"先檢查外資訊號還有沒有效：{hp}。檢查完再決定要不要繼續"])
    return f"台指｜規則帳戶掉 {-(ACCT_CHECK_S if sm else ACCT_CHECK) * 100:.0f}%，要檢查", "\n".join(
        [top + f"回測最多掉 {-HIST['txLong']['acctDDS' if sm else 'acctDD']:.1f}%",
         "進出場照常做，但先檢查：最近幾筆有沒有照規則、資料有沒有晚",
         f"外資訊號還有效的把握：{hp}",
         f"掉到 {-ACCT_STOP * 100:.0f}% 會再通知，那時就先暫停"])


PAUSED = "⚠ 規則帳戶（照你的倍數算）掉超過 35%，現在是暫停：檢查完再決定要不要做這筆"


def roll_msg(out):
    """下一個交易日是台指結算日，而且規則手上有（或那天要進場）期貨 → (結算日, 標題, 內文)；不用提醒就回傳 None。
    K 線資料從結算日 08:45 起用下個月的合約、停損價不跟著價差移（回測就是這樣算；停損跟著價差移的結果一樣，都是 108.5%）。"""
    d = mktdays.next_day(out["tx"]["date"])
    if not gap10.settle_day(d):
        return None
    act = lambda x: (x.get("pending") or {}).get("action")
    L, H = out["systems"]["txLong"], out["systems"]["txShort"]
    ps, tw = out.get("postShort") or {}, (out.get("sleeves") or {}).get("tw") or {}
    have = [n for n, ok in (("台指多單", L.get("pos") and act(L) != "exit"), ("外資轉空後的空單", ps.get("status") == "hold"),
                            ("台指空單", H.get("pos") and act(H) != "exit"), ("小型 0050 期貨", tw.get("held") and tw.get("want"))) if ok]
    new = act(L) == "enter" or act(H) == "enter" or ps.get("status") == "pending" or (tw.get("want") and not tw.get("held"))
    if not have and not new:
        return None
    m1, m2 = int(d[5:7]), int(d[5:7]) % 12 + 1
    lines = []
    if have:
        lines += ["規則手上有：" + "、".join(have), f"明天 08:45 開盤把 {m1} 月的平掉、同時做同方向的 {m2} 月，口數一樣；不換的話 13:30 會自動結清，部位就沒了",
                  f"停損單也重掛在 {m2} 月，價位照推播的數字，不用加減兩個月的價差"]
    if new:
        lines.append(f"明天開盤要新進場的單，直接做 {m2} 月")
    return d, f"台指｜明天結算：08:45 換到 {m2} 月" if have else f"台指｜明天結算：新進場的單做 {m2} 月", "\n".join(lines)


def notify(out, data_dir):
    """費半與做空的進出場推播（台指做多由 swing.py 推）。"""
    sp = os.path.join(data_dir, "signals_state.json")
    st = json.load(open(sp, encoding="utf-8")) if os.path.exists(sp) else {}
    capital = swing.capital_now()
    if out.get("ruleAccount") and not (out.get("lev8") or {}).get("wait"):      # 規則帳戶掉到檢查線、暫停線各推一次（2026/12/24 起）
        for key, cap, chk in (("acct", swing.SMALL_CAP, ACCT_CHECK), ("acctS", 1, ACCT_CHECK_S)):      # 標準倍數、小帳戶 1.5 倍各記各的（2026/12/25 起），推播只推自己那一份
            if key == "acctS" and not (swing.is_small(1) and out["ruleAccount"].get("small")):
                continue
            was = st.get(key, 0)
            lv = acct_level(acct_of(out, cap)["dd"], was, chk)
            if lv > was and key == acct_key(capital):
                msg = acct_msg(out, lv, capital)
                ok, r = swing.send(msg[0], msg[1], 5 if lv == 2 else 4)
                out.setdefault("push", {})["acct"] = r
                if not ok:
                    continue
            if lv or key in st:
                st[key] = lv
    pz = st.get(acct_key(capital)) == 2                    # 暫停中：進場的推播多一行提醒（swing.py、gap10.py、night.py 用 paused()）
    for key in ("soxLong", "txShort"):
        s = out["systems"][key]
        msg = None
        if s["pending"]:
            act = "進場" if s["pending"]["action"] == "enter" else "出場"
            when = us_when(s["pending"]["signalDate"] if "散戶" not in s["pending"]["why"] else release(s["pending"]["signalDate"])) if key == "soxLong" else WHEN[key]
            msg = (f"{NAMES[key]}｜{when}{act}", s["pending"]["why"] + (f"\n停損看費半：成交時指數 − 2×ATR（約 {2 * out['sox']['atr']:,.0f} 點）" if key == "soxLong" and act == "進場" else ""))
            if key == "txShort" and act == "進場":
                msg = (msg[0], (PAUSED + "\n" if pz else "") + f"賣：{qty(out, capital, 'retail')}（資金以 {capital / 10000:,.0f} 萬算" + (f"，行情差已用 {CUT_K:g} 倍" if is_cut(out) else "") + "）\n"
                       + f"停損：成交價 + {round(swing.INIT_K * out['tx']['atr']):,} 點，日盤觸價單\n理由：" + msg[1])
        elif s["lastClosed"]:
            c = s["lastClosed"]; msg = (f"{NAMES[key]}｜已出場（{c['why']}）", f"{c['entryDate']} → {c['exitDate']}：{c['pct']:+.1f}%，{c['R']:+.2f}R")
        if msg:
            k = f"{key}|{msg[0]}|{(s['pending'] or {}).get('signalDate') or (s['lastClosed'] or {}).get('exitDate')}"
            if st.get(key) != k:
                ok, r = swing.send(msg[0], msg[1], 4)
                out.setdefault("push", {})[key] = r
                if ok:
                    st[key] = k
    g = out["systems"]["txLong"].get("gap")
    if g and g["level"] in ("watch", "warn"):
        k = f"gap|{g['level']}|{g['rows'][-1]['date']}"
        if st.get("gap") != k:
            ok, r = swing.send("台指做多｜開盤跳空監測" + ("：可能被搶跑" if g["level"] == "warn" else "：跳空偏大"), g["text"], 4 if g["level"] == "warn" else 3)
            out.setdefault("push", {})["gap"] = r
            if ok:
                st["gap"] = k
    # 跳空單、夜盤單碰到停用線：推一次，之後 gap10.py、night.py 不再推進場。0.75 和 0.5 ATR 兩個版本各記各的，只推自己帳戶在做的那個
    for key, name in (("gap10", "空手日跳空單"), ("night", "空手時的夜盤單")):
        sec = out.get(key) or {}
        own = gap10.mine(sec, capital, out["tx"].get("atr"), out["tx"].get("close"))
        for sfx in ("", "S"):
            x, k = sec.get("stats" + sfx) or {}, key + sfx
            if not x.get("stop"):
                st.pop(k, None)
            elif st.get(k) != "stop":
                if x is own:
                    ok, r = swing.send(f"台指｜{name}先停用", f"{x['n']} 筆累計 {x['cum']:+.1f} ATR，最多從高點回落 {-x['maxDD']:.1f} ATR，超過停用線 {-x['line']:.0f} ATR\n之後不再推這種單，檢查過才會恢復；其他規則照常", 4)
                    out.setdefault("push", {})[key] = r
                    if not ok:
                        continue
                st[k] = "stop"
    b, bk = gap10.both(out, capital), gap10.both_key()      # 兩招合計從高點賠掉帳戶 15%：推一次，兩招都停（2026/12/25 起）。狀態檔只記「停了」，不寫賠幾 %（會看出資金）
    if b["stop"] and st.get("flat2") != bk:
        ok, r = swing.send("台指｜兩招空手單先停用", f"早盤跳空單和夜盤單合計 {b['n']} 筆，從高點最多賠掉帳戶的 {-b['maxDD'] * 100:.1f}%，超過停用線 {gap10.BOTH_LINE * 100:.0f}%\n"
                           "之後兩種單都不再推，檢查過才會恢復；昨晚的夜盤單如果還在，照原本的停損和 08:45 平倉；其他規則照常", 5)
        out.setdefault("push", {})["flat2"] = r
        if ok:
            st["flat2"] = bk
    elif st.get("flat2") not in (None, bk):                    # 檢查完改了 START：舊的記號拿掉
        st.pop("flat2")
    rm = roll_msg(out)                              # 明天結算：手上有期貨就提醒換月（以前沒有提醒，2026/12/25 起）
    if rm and st.get("roll") != rm[0]:
        ok, r = swing.send(rm[1], rm[2], 5)
        out.setdefault("push", {})["roll"] = r
        if ok:
            st["roll"] = rm[0]
    ps = out.get("postShort")
    v8 = out.get("lev8")
    if v8 and not v8["wait"]:                       # 行情差：開始、恢復各推一次
        now8 = "on" if v8["on"] else "off"
        if st.get("lev8", "off") != now8:
            msg = lev8_msg(out, capital)
            ok, r = swing.send(msg[0], msg[1], 4)
            out.setdefault("push", {})["lev8"] = r
            if ok:
                st["lev8"] = now8
        else:
            st["lev8"] = now8
    # 第 1 天的外資資料晚到（隔天才有）：規則已經在今天開盤回補，但昨晚沒推過 → 補推一次
    missed = bool(ps and ps["status"] == "done" and ps.get("cut") and ps.get("why") == WHY1 and st.get("post") != f"post|cover|{ps['entryDate']}")
    if ps and (ps["status"] in ("pending", "cover", "stopped") or missed):
        tx = out["tx"]
        d1 = ps.get("day1")
        cut_s = f"放空第 1 天外資單日回補 {d1['chg']:,} 口，超過門檻 {d1['line']:,} 口（{POST_CUT_K:g} 倍標準差）→ 只放空 1 天" if ps.get("cut") and d1 else ""
        if ps["status"] == "pending":
            note = f"，行情差已用 {CUT_K:g} 倍" if is_cut(out) else f"，低於 {swing.SMALL_CAP / 10000:.0f} 萬已用 {swing.SMALL_K:g} 倍" if swing.is_small(capital) else ""
            q = qty(out, capital, "post")
            msg = ("台指｜明天 08:45 開盤放空（抱 1～2 天）",
                   (PAUSED + "\n" if pz else "") +
                   f"{'賣' if q.startswith('微台') else '買'}：{q}（資金以 {swing.share(capital) / 10000:,.0f} 萬算{note}）\n"
                   f"停損：成交價 + {ps['stopDist']:,} 點，日盤觸價單（隔天開盤還在停損上就開盤回補）\n"
                   f"夜盤另外掛緊急停損：成交價 + {ps['nightDist']:,} 點（停損再多 0.5 ATR），夜盤漲到就回補\n第 1 天收盤後看外資：單日回補超過門檻（現在約 {(out.get('foreignDay') or {}).get('next') or 0:,} 口）就隔天 08:45 回補，沒有就抱滿 2 天；要回補的前一晚會推播\n理由：外資轉空，多單出場的同一個開盤反手")
        elif ps["status"] == "cover":
            late = cover_late(tx["date"])
            msg = ("台指｜空單照規則 08:45 就該回補" if late else "台指｜明天 08:45 開盤回補空單",
                   (cut_s or WHY2) + f"（{ps['entryDate']} 進場 {ps['entry']:,.0f}，{tx['date'][5:]} 收 {ps['close']:,.0f}，{ps['pct']:+.1f}%）"
                   + {"": "", "now": "\n還沒回補的話，現在就回補", "next": "\n還沒回補的話，下一個 08:45 開盤就回補"}[late])
        elif missed:
            msg = ("台指｜空單照規則 08:45 就該回補", cut_s + f"（{ps['entryDate']} 進場 {ps['entry']:,.0f}，照規則回補在 {ps['exit']:,.0f}，{ps['pct']:+.1f}%）\n外資資料晚到，現在才能確定。還沒回補的話，下一個 08:45 開盤就回補")
        elif ps.get("night"):
            msg = ("台指｜空單夜盤碰到緊急停損，已回補", f"{ps['entryDate']} 進場 {ps['entry']:,.0f}，夜盤緊急停損 {ps['nightStop']:,.0f}，回補在 {ps['exit']:,.0f}（{ps['pct']:+.1f}%）。還沒回補的話，現在就回補")
        else:
            msg = ("台指｜空單碰到停損，已回補", f"{ps['entryDate']} 進場 {ps['entry']:,.0f}，停損 {ps['stop']:,.0f}（{ps['pct']:+.1f}%）。還沒回補的話，下一個開盤就回補")
        k = f"post|{ps['status']}|{out['tx']['date']}"
        if st.get("post") != k:
            ok, r = swing.send(msg[0], msg[1], 4)
            out.setdefault("push", {})["post"] = r
            if ok:
                st["post"] = k
    for key in ("tw", "us"):
        sl = (out.get("sleeves") or {}).get(key)
        if not sl or sl["action"] not in ("buy", "sell", "adjust"):
            continue
        k = f"etf_{key}|{sl['action']}|{sl['date']}"
        if st.get("etf_" + key) == k:
            continue
        act = {"buy": "買進", "sell": "賣出", "adjust": "調整"}[sl["action"]]
        if key == "tw":                    # 小型 0050 期貨：08:45 開盤就能換，不用等 0050 的 09:00
            px, part = (out.get("etf") or {}).get("close"), swing.share(capital)
            now, to = srf_text(part, sl["held"], px), srf_text(part, sl["weight"], px)
            if sl["action"] == "adjust" and now == to and srf_lots(part, sl["weight"], px):
                st["etf_tw"] = k           # 比例變了、口數沒變：不用動，也不吵
                continue
            title = f"台灣帳戶 0050｜明天 08:45 開盤{act}小型 0050 期貨"
            msg = sl["why"] + ("\n手上的小型 0050 期貨（或 0050）全部出場" if sl["action"] == "sell" else
                               f"\n{'買' if sl['action'] == 'buy' else '調整到'}：{to}，約帳戶的 {sl['weight'] * 100:.0f}%（資金以 {part / 10000:,.0f} 萬算）；波動越大買越少\n量不多，用限價單掛在 0050 現價附近；每月第三個週三結算，要續抱就在那之前換到下個月")
        else:
            title = f"美國帳戶 EWT｜{us_tonight(out['tx']['date'])}{act} EWT"
            msg = sl["why"] + ("" if sl["action"] == "sell" else f"\n買到帳戶的 {sl['weight'] * 100:.0f}%；波動越大買越少")
        ok, r = swing.send(title, msg, 3)
        out.setdefault("push", {})["etf_" + key] = r
        if ok:
            st["etf_" + key] = k
    for title, msg, k, v in spread.messages(out, sys.modules[__name__], capital, st):      # 分三份、避險三腳：停用中（out["spread"] 是 None）就沒有東西
        ok, r = swing.send(title, msg, 4)
        if ok:
            st[k] = v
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
    print("0050", o["etf"], o["sleeves"], "外資轉空後放空", o["postShort"])
    print("外資", o["foreign"]["date"], o["foreign"]["z"], "散戶", o["retail"], o["log"])
