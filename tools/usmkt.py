"""美股風險濾網（台指做多用）：標普 500 二十天報酬、費半距 200 日均線。

規則（研究：2026/12「波段規則總體檢」，2018/8～2026/12 回測，40 萬全放台灣帳戶）：
- 訊號日（台股收盤）看「台股日期之前最後一個美股收盤」（台股開盤前就已知道，不偷看）。
- 標普 500 二十個交易日報酬 < −5% → 這次做多訊號不進場。
- 否則，費半收盤距自己的 200 日均線 < +10% → 這筆微台口數減半（停損距離不變）。
- 兩個一起：Sharpe 1.85→2.22，最大回檔 −34.5%→−17.9%，40 萬 3,864 萬→4,005 萬。
- 資料缺（檔案沒有、太舊超過 10 天、不夠 200 根）就不套用該濾網（照原規則做），並在 text 註明。

資料：data/spx_1d.csv（Yahoo ^GSPC）、data/sox_1d.csv（Yahoo ^SOX，signals.py 也寫同一個檔）。
用法：python tools/usmkt.py [--data DIR]   # 抓最新日K存檔（update.yml 在 swing.py 前跑）
"""
import csv, json, os, sys, urllib.request
from datetime import date, datetime, timedelta, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36"}
KEEP = 400
SPX_SKIP = -0.05     # 標普 20 天報酬低於這個 → 不進場
SOX_HALF = 0.10      # 費半距 200 日線低於這個 → 口數減半
MAX_AGE = 10         # 美股資料最多舊幾天（日曆天）
FILES = {"^GSPC": "spx_1d.csv", "^SOX": "sox_1d.csv"}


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


def update(data_dir, sym, fname, offline=False, log=None, rng="1y"):
    """抓 Yahoo 日K併進 data/<fname>（保留最後 KEEP 根），回傳 {日期: [o,h,l,c]}（含 hist）。"""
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


def risk_filter(spx, sox, d):
    """台股訊號日 d 的濾網：{usDate, spx20, soxGap, skip, half, size, text}。spx／sox＝{日期: [o,h,l,c]}。"""
    out = {"date": d, "usDate": None, "spx20": None, "soxGap": None, "skip": False, "half": False, "size": 1.0}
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
    if out["spx20"] is not None and out["spx20"] < SPX_SKIP:
        out["skip"] = True; out["size"] = 0.0
        notes.insert(0, f"標普 20 天 {out['spx20'] * 100:+.1f}%（跌超過 5%）→ 不進場")
    elif out["soxGap"] is not None and out["soxGap"] < SOX_HALF:
        out["half"] = True; out["size"] = 0.5
        notes.insert(0, f"費半距 200 日線 {out['soxGap'] * 100:+.1f}%（不到 +10%）→ 口數減半")
    else:
        notes.insert(0, "美股濾網：正常口數")
    if out["spx20"] is not None and not out["skip"]:
        notes.append(f"標普 20 天 {out['spx20'] * 100:+.1f}%")
    if out["soxGap"] is not None and not out["half"]:
        notes.append(f"費半距 200 日線 {out['soxGap'] * 100:+.1f}%")
    out["text"] = "；".join(notes)
    return out


def load(data_dir):
    """只讀檔（不連網）：swing.py／signals.py 用。"""
    return read(data_dir, FILES["^GSPC"]), read(data_dir, FILES["^SOX"])


if __name__ == "__main__":
    d = os.path.join(ROOT, "data")
    if "--data" in sys.argv:
        d = sys.argv[sys.argv.index("--data") + 1]
    log = {}
    spx = update(d, "^GSPC", FILES["^GSPC"], log=log)
    sox = update(d, "^SOX", FILES["^SOX"], log=log)
    nd = (date.fromisoformat(max(spx)) + timedelta(days=1)).isoformat() if spx else date.today().isoformat()
    print(log, risk_filter(spx, sox, nd))
