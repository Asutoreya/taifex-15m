"""美股風險濾網（台指做多用）：標普 500 二十天報酬、VIX、費半距 200 日均線。

規則（研究：2026/12「波段規則總體檢」，2018/8～2026/12 回測，40 萬全放台灣帳戶）：
- 訊號日（台股收盤）看「台股日期之前最後一個美股收盤」（台股開盤前就已知道，不偷看）。
- 標普 500 二十個交易日報酬 < −5% → 這次做多訊號不進場。
- 否則，費半收盤距自己的 200 日均線 < +10% → 這筆微台口數減半（停損距離不變）。
- 兩個一起：Sharpe 1.85→2.22，最大回檔 −34.5%→−17.9%，40 萬 3,864 萬→4,005 萬。
- 台指在 200 日線下（2026/12/19 加入，研究 research/swing_2026_12/gemini/）：沒有被標普擋下、台指訊號日收盤在 200 日線下
  → 最多半倉、不加大。真實訊號回測不變（那幾筆本來就因費半弱減半），81 組鄰近參數最差 5% 回檔 −34.1%→−30.1%；
  假訊號 1998～2026 金融海嘯回檔中位 −36%→−33%。
- VIX 加大（2026/12/19 加入，研究「大跌後加碼」research/swing_2026_12/crash/）：沒有被標普擋下、VIX 收盤 ≥ 25、
  而且台指訊號日收盤在季線（60 日線）上 → 不減半，目標槓桿 ×1.5（總槓桿最多 3 倍：swing.MAX_LEV，2026/12/20 起）。先後：標普不進場 ＞ 台指在 200 日線下最多半倉 ＞ VIX 加大 ＞ 費半減半。
  40 萬（現行規則、今天級距）6,507 萬→1.03 億、年化 87.9%→98.9%、回檔 −17.9%→−26.0%；81 組鄰近參數最差 5% 回檔 −30%→−34%
  （不看季線是 1.40 億，但最差 5% −47%：2022 長空頭在季線下加大一再停損）。VIX 也蓋過標普不進場的話回檔 −48%，所以標普優先。
  費半兩倍不用（VIX 高時進場反而差）。
- 資料缺（檔案沒有、太舊超過 10 天、不夠 200 根）就不套用該濾網（照原規則做），並在 text 註明。

資料：data/spx_1d.csv（Yahoo ^GSPC）、data/sox_1d.csv（Yahoo ^SOX，signals.py 也寫同一個檔）、data/vix_1d.csv（Yahoo ^VIX）。
用法：python tools/usmkt.py [--data DIR]   # 抓最新日K存檔（update.yml 在 swing.py 前跑）
"""
import csv, json, os, sys, urllib.request
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36"}
KEEP = 400
SPX_SKIP = -0.05     # 標普 20 天報酬低於這個 → 不進場
SOX_HALF = 0.10      # 費半距 200 日線低於這個 → 口數減半
VIX_BOOST = 25.0     # VIX 收盤 ≥ 這個 → 不減半、槓桿 ×VIX_MULT
VIX_MULT = 1.5
MAX_AGE = 10         # 美股資料最多舊幾天（日曆天）
FILES = {"^GSPC": "spx_1d.csv", "^SOX": "sox_1d.csv", "^VIX": "vix_1d.csv"}


# 收盤（當地時間，留幾分鐘讓報價定案；台股報價晚 20 分鐘）。還沒收盤的那天不存：排程常延遲到盤中才跑，
# Yahoo 會給還在變的當日K，2026/12/23 以前被當成收盤價（0050、加權指數、費半都發生過）。
SESSION = {"US": ("America/New_York", (16, 16)), "TW": ("Asia/Taipei", (13, 55))}


def now_utc():
    return datetime.now(timezone.utc)


def is_closed(d, mk="US", now=None):
    """日期 d 的那個交易日收盤了沒（now＝有時區的時間，預設現在）。"""
    tz, hm = SESSION[mk]
    t = (now or now_utc()).astimezone(ZoneInfo(tz))
    today = t.strftime("%Y-%m-%d")
    return d < today or (d == today and (t.hour, t.minute) >= hm)


def _get(url, timeout=30):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def read(data_dir, fname):
    """{日期: [o, h, l, c]}；先讀 data/hist/ 起始檔再讀滾動檔。"""
    rows = {}
    for src in (os.path.join(data_dir, "hist", fname), os.path.join(data_dir, fname)):
        if os.path.exists(src):
            for r in csv.DictReader(open(src, encoding="utf-8")):
                try:
                    rows[r["time"]] = [float(r["open"]), float(r["high"]), float(r["low"]), float(r["close"])]
                except (KeyError, ValueError):
                    pass
    return rows


def update(data_dir, sym, fname, offline=False, log=None, rng="1y", mk="US"):
    """抓 Yahoo 日K併進 data/<fname>（保留最後 KEEP 根），回傳 {日期: [o,h,l,c]}（含 hist）。mk＝市場，還沒收盤的那天不存。"""
    log = {} if log is None else log
    key = fname.split("_")[0]
    rows = read(data_dir, fname)
    if not offline:
        try:
            res = None
            for host in ("query1", "query2"):
                try:
                    q = urllib.request.quote(sym)
                    res = json.loads(_get(f"https://{host}.finance.yahoo.com/v8/finance/chart/{q}?interval=1d&range={rng}"))["chart"]["result"][0]
                    break
                except Exception as e:  # noqa
                    log[key + "_" + host] = repr(e)[:150]
            qd = res["indicators"]["quote"][0]; off = res["meta"].get("gmtoffset", 0)
            for i, ts in enumerate(res["timestamp"]):
                o, h, l, c = (qd[k][i] for k in ("open", "high", "low", "close"))
                if None not in (o, h, l, c):
                    rows[datetime.fromtimestamp(ts + off, timezone.utc).strftime("%Y-%m-%d")] = [round(o, 2), round(h, 2), round(l, 2), round(c, 2)]
            log[key] = "ok"
        except Exception as e:  # noqa
            log[key] = "ERR " + repr(e)[:150]
    rows = {d: v for d, v in rows.items() if is_closed(d, mk)}
    keep = sorted(rows)[-KEEP:]
    with open(os.path.join(data_dir, fname), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["time", "open", "high", "low", "close"])
        for d in keep:
            w.writerow([d] + rows[d])
    return rows


def _closes_before(rows, d):
    """美股日期 < d 的收盤（依日期排序）。"""
    ds = sorted(x for x in rows if x < d)
    return ds, [rows[x][3] for x in ds]


def _fresh(last, d):
    return (date.fromisoformat(d) - date.fromisoformat(last)).days <= MAX_AGE


def next_signal_day(tx_date, *rows):
    """下一個訊號日（給頁面預覽）：最後一根台指的下一個平日；美股已經收到更後面（台股休市）就用美股最新一天的隔天，
    這樣 risk_filter 一定看到最新的美股收盤。"""
    d = date.fromisoformat(tx_date) + timedelta(days=1)
    while d.weekday() >= 5:
        d += timedelta(days=1)
    last = max((max(r) for r in rows if r), default=None)
    return max(d.isoformat(), (date.fromisoformat(last) + timedelta(days=1)).isoformat() if last else "")


def risk_filter(spx, sox, d, vix=None, tw_above=None, tw_below200=None):
    """台股訊號日 d 的濾網：{usDate, spx20, soxGap, vix, twAbove, skip, half, boost, size, text}。spx／sox／vix＝{日期: [o,h,l,c]}。
    vix＝None（沒給）就不看 VIX（舊行為）；給了但資料缺／太舊 → 不加大。
    tw_above＝台指訊號日收盤是否在季線上（True／False；None＝不檢查，只給測試用）：False 就不加大。
    tw_below200＝台指訊號日收盤是否在 200 日線下：True → 最多半倉、不加大（先後在標普之後、VIX 之前）。"""
    out = {"date": d, "usDate": None, "spx20": None, "soxGap": None, "vix": None, "vixDate": None,
           "twAbove": tw_above, "below200": tw_below200, "skip": False, "half": False, "boost": False, "size": 1.0}
    notes = []
    ds, c = _closes_before(spx or {}, d)
    if len(c) >= 21 and _fresh(ds[-1], d):
        out["spx20"] = round(c[-1] / c[-21] - 1, 4); out["usDate"] = ds[-1]
    else:
        notes.append("標普資料缺，不套用")
    ds2, c2 = _closes_before(sox or {}, d)
    if len(c2) >= 200 and _fresh(ds2[-1], d):
        out["soxGap"] = round(c2[-1] / (sum(c2[-200:]) / 200) - 1, 4); out["usDate"] = out["usDate"] or ds2[-1]
    else:
        notes.append("費半資料缺，不套用")
    if vix is not None:
        ds3, c3 = _closes_before(vix, d)
        if c3 and _fresh(ds3[-1], d):
            out["vix"] = round(c3[-1], 2); out["vixDate"] = ds3[-1]
        else:
            notes.append("VIX 資料缺，不加大")
    if out["spx20"] is not None and out["spx20"] < SPX_SKIP:
        out["skip"] = True; out["size"] = 0.0
        notes.insert(0, f"標普 20 天 {out['spx20'] * 100:+.1f}%（跌超過 5%）→ 不進場")
    elif tw_below200:
        out["half"] = True; out["size"] = 0.5
        notes.insert(0, "台指在 200 日線下 → 最多半倉、不加大")
    elif out["vix"] is not None and out["vix"] >= VIX_BOOST and tw_above is not False:
        out["boost"] = True; out["size"] = VIX_MULT
        notes.insert(0, f"VIX {out['vix']:.1f}（≥ {VIX_BOOST:g}）且台指在季線上 → 不減半、槓桿 ×{VIX_MULT:g}（總槓桿最多 3 倍）")
    elif out["soxGap"] is not None and out["soxGap"] < SOX_HALF:
        out["half"] = True; out["size"] = 0.5
        notes.insert(0, f"費半距 200 日線 {out['soxGap'] * 100:+.1f}%（不到 +10%）→ 口數減半")
    else:
        notes.insert(0, "美股濾網：正常口數")
    if out["spx20"] is not None and not out["skip"]:
        notes.append(f"標普 20 天 {out['spx20'] * 100:+.1f}%")
    if out["soxGap"] is not None and not (out["half"] and not tw_below200):
        notes.append(f"費半距 200 日線 {out['soxGap'] * 100:+.1f}%")
    if out["vix"] is not None and not out["boost"]:
        why = "200 日線" if tw_below200 else "季線" if tw_above is False else None
        notes.append(f"VIX {out['vix']:.1f}" + (f"（台指在{why}下，不加大）" if out["vix"] >= VIX_BOOST and why and not out["skip"] else ""))
    out["text"] = "；".join(notes)
    return out


def load(data_dir):
    """只讀檔（不連網）：swing.py／signals.py 用。"""
    return read(data_dir, FILES["^GSPC"]), read(data_dir, FILES["^SOX"])


def load_vix(data_dir):
    return read(data_dir, FILES["^VIX"])


if __name__ == "__main__":
    d = os.path.join(ROOT, "data")
    if "--data" in sys.argv:
        d = sys.argv[sys.argv.index("--data") + 1]
    log = {}
    spx = update(d, "^GSPC", FILES["^GSPC"], log=log)
    sox = update(d, "^SOX", FILES["^SOX"], log=log)
    vix = update(d, "^VIX", FILES["^VIX"], log=log)
    nd = (date.fromisoformat(max(spx)) + timedelta(days=1)).isoformat() if spx else date.today().isoformat()
    print(log, risk_filter(spx, sox, nd, vix))
