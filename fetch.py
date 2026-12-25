"""
台指期（TX）15分K / 1小時K 產生器
資料來源：臺灣期貨交易所「前30個交易日期貨每筆成交資料」（公開、免註冊）
  https://www.taifex.com.tw/cht/3/dlFutPrevious30DaysSalesData
每次執行：
  1. 讀下載頁，找出每個交易日的 CSV 壓縮檔
  2. 下載還沒處理過的、以及最近 3 個交易日（夜盤／日盤會分兩次公布，要重抓）
  3. 只取 TX（大台）一般月份契約，每個盤別取成交量最大的契約（＝近月，結算日自動換月）
  4. 合成 15 分K（data/bars/<交易日>.csv），合併成 data/tx_15m.csv、data/tx_60m.csv
  5. 計算 5/20/60/120/200/240MA 與型態偵測，輸出 data/latest.json
"""
import csv, io, json, os, re, sys, time, zipfile
from datetime import datetime, timedelta, date
import urllib.error, urllib.request

ROOT = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(ROOT, "data")
BARS = os.path.join(DATA, "bars")
LIST_URL = "https://www.taifex.com.tw/cht/3/dlFutPrevious30DaysSalesData"
BASE = "https://www.taifex.com.tw/file/taifex/Dailydownload/DailydownloadCSV/"
UA = {"User-Agent": "Mozilla/5.0 (taifex-15m; github actions)"}
MAS = [5, 20, 60, 120, 200, 240]


def get(url, tries=3):
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=120) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            last = e
            if e.code in (403, 404):       # 網站擋住或沒有這個檔：重試沒有用
                break
            time.sleep(5 * (i + 1))
        except Exception as e:  # noqa
            last = e
            time.sleep(5 * (i + 1))
    raise last


def list_files():
    """回傳 [(交易日 date, 檔名)]，由舊到新"""
    html = get(LIST_URL).decode("utf-8", "replace")
    names = sorted(set(re.findall(r"Daily_(\d{4})_(\d{2})_(\d{2})\.zip", html)))
    out = [(date(int(y), int(m), int(d)), f"Daily_{y}_{m}_{d}.zip") for y, m, d in names]
    if not out:
        raise RuntimeError("下載頁找不到任何檔案，網頁格式可能改了")
    return sorted(out)


def warn(msg):
    """印在 Actions 頁面上的警告（不用登入也看得到，出事時才找得到原因）。"""
    print(f"::warning title=期交所資料::{msg}")


def guess_files(have, now=None):
    """下載頁打不開（維護、改版）時：檔名就是交易日，直接猜最近 5 個交易日＋下一個交易日（夜盤算下一個交易日的）。have＝已經有的檔名，用來排出前一個交易日。"""
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    import mktdays
    d = (now or datetime.utcnow() + timedelta(hours=8)).date()
    out, x = {mktdays.next_day(d.isoformat())}, d
    while len(out) < 6:
        if mktdays.is_open(x.isoformat()):
            out.add(x.isoformat())
        x -= timedelta(days=1)
    out |= {f[6:16].replace("_", "-") for f in have}
    return [(date.fromisoformat(k), f"Daily_{k.replace('-', '_')}.zip") for k in sorted(out)]


def session_of(t):
    """t = 秒數（當天 00:00 起算）。日盤 08:45–13:45，其餘為夜盤"""
    return "day" if 8 * 3600 + 45 * 60 <= t <= 13 * 3600 + 45 * 60 else "night"


def parse_ticks(raw, td, prev_td):
    """解析一個交易日的壓縮檔，回傳 TX 一般月份契約的成交 [(datetime, 契約, 價, 量, 盤別)]"""
    z = zipfile.ZipFile(io.BytesIO(raw))
    rows = []
    for name in z.namelist():
        if not name.lower().endswith(".csv"):
            continue
        text = z.read(name).decode("big5", "replace")
        for r in csv.reader(io.StringIO(text)):
            if len(r) < 6:
                continue
            code = r[1].strip()
            if code != "TX":
                continue
            month = r[2].strip()
            if not re.fullmatch(r"\d{6}", month):  # 排除週契約（W）與價差（/）
                continue
            try:
                d = r[0].strip(); hhmmss = r[3].strip().zfill(6)
                price = float(r[4]); qty = float(r[5])
            except ValueError:
                continue
            t = int(hhmmss[:2]) * 3600 + int(hhmmss[2:4]) * 60 + int(hhmmss[4:6])
            ses = session_of(t)
            rd = datetime.strptime(d, "%Y%m%d").date()
            # 夜盤屬於下一個交易日：若檔案用「交易日」標日期，換回實際日曆日
            if ses == "night" and rd >= td:
                cal = prev_td if t >= 15 * 3600 else prev_td + timedelta(days=1)
            else:
                cal = rd
            if t in (13 * 3600 + 45 * 60, 5 * 3600):  # 收盤那一秒併入最後一根
                t -= 1
            dt = datetime(cal.year, cal.month, cal.day) + timedelta(seconds=t)
            rows.append((dt, month, price, qty / 2.0, ses))  # 成交數量為買賣合計，除以2
    return rows


def ticks_to_15m(rows):
    """每個盤別取成交量最大的契約，合成 15 分K"""
    vol = {}
    for dt, m, p, q, ses in rows:
        vol[(ses, m)] = vol.get((ses, m), 0) + q
    pick = {}
    for (ses, m), v in vol.items():
        if ses not in pick or v > vol[(ses, pick[ses])]:
            pick[ses] = m
    bars = {}
    for dt, m, p, q, ses in sorted(rows, key=lambda x: x[0]):
        if pick.get(ses) != m:
            continue
        k = dt.replace(minute=dt.minute // 15 * 15, second=0, microsecond=0)
        b = bars.get(k)
        if b is None:
            bars[k] = [p, p, p, p, q, m, ses]
        else:
            b[1] = max(b[1], p); b[2] = min(b[2], p); b[3] = p; b[4] += q
    return [(k, *v) for k, v in sorted(bars.items())]


def write_bars(td, bars):
    os.makedirs(BARS, exist_ok=True)
    with open(os.path.join(BARS, f"{td.isoformat()}.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["time", "open", "high", "low", "close", "volume", "contract", "session"])
        for k, o, h, l, c, v, m, ses in bars:
            w.writerow([k.strftime("%Y-%m-%d %H:%M"), o, h, l, c, int(v), m, ses])


def load_all_15m():
    allb = {}
    if not os.path.isdir(BARS):
        return []
    for fn in sorted(os.listdir(BARS)):
        with open(os.path.join(BARS, fn)) as f:
            for r in csv.DictReader(f):
                allb[r["time"]] = {"t": r["time"], "o": float(r["open"]), "h": float(r["high"]), "l": float(r["low"]),
                                   "c": float(r["close"]), "v": int(float(r["volume"])), "m": r["contract"], "s": r["session"]}
    return [allb[k] for k in sorted(allb)]


def to_60m(b15):
    """日盤 08:45 起算、夜盤 15:00 起算的 1 小時K"""
    out = {}
    for b in b15:
        dt = datetime.strptime(b["t"], "%Y-%m-%d %H:%M")
        if b["s"] == "day":
            base = dt.replace(hour=8, minute=45)
        else:
            base = dt.replace(hour=15, minute=0) if dt.hour >= 15 else (dt - timedelta(days=1)).replace(hour=15, minute=0)
        k = base + timedelta(hours=int((dt - base).total_seconds() // 3600))
        key = k.strftime("%Y-%m-%d %H:%M")
        o = out.get(key)
        if o is None:
            out[key] = {"t": key, "o": b["o"], "h": b["h"], "l": b["l"], "c": b["c"], "v": b["v"], "m": b["m"], "s": b["s"]}
        else:
            o["h"] = max(o["h"], b["h"]); o["l"] = min(o["l"], b["l"]); o["c"] = b["c"]; o["v"] += b["v"]
    return [out[k] for k in sorted(out)]


def add_ma(bars):
    cs = [b["c"] for b in bars]
    for p in MAS:
        s = 0.0
        for i, c in enumerate(cs):
            s += c
            if i >= p:
                s -= cs[i - p]
            bars[i][f"ma{p}"] = round(s / p, 2) if i >= p - 1 else None
    return bars


def write_csv(path, bars):
    keys = ["t", "o", "h", "l", "c", "v", "m", "s"] + [f"ma{p}" for p in MAS]
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["time", "open", "high", "low", "close", "volume", "contract", "session"] + [f"ma{p}" for p in MAS])
        for b in bars:
            w.writerow([b.get(k) if b.get(k) is not None else "" for k in keys])


def main():
    os.makedirs(DATA, exist_ok=True)
    state_p = os.path.join(DATA, "state.json")
    state = json.load(open(state_p)) if os.path.exists(state_p) else {"done": {}}
    try:
        files = list_files()
    except Exception as e:  # noqa  2026/12/25 休市日早上發生過：下載頁一壞，後面的規則、推播就全部沒跑
        blocked = getattr(e, "code", 0) == 403
        warn(f"下載頁讀不到（{type(e).__name__}: {str(e)[:120]}），" + ("這次用備援行情" if blocked else "改成直接猜檔名"))
        files = [] if blocked else guess_files(state["done"])
    tds = [td for td, _ in files]
    recent = set(tds[-3:])
    changed = 0
    for i, (td, fn) in enumerate(files):
        if fn in state["done"] and td not in recent and not state["done"][fn].get("alt"):      # alt＝備援行情存的，要用官方的蓋掉
            continue
        prev_td = tds[i - 1] if i > 0 else td - timedelta(days=3 if td.weekday() == 0 else 1)
        try:
            raw = get(BASE + fn)
        except Exception as e:
            print("下載失敗", fn, e); continue
        try:
            rows = parse_ticks(raw, td, prev_td)
        except Exception as e:  # noqa  檔案壞掉（下載到錯誤頁、還在產生中）：跳過這一天，下次再抓
            warn(f"{fn} 讀不了（{type(e).__name__}: {str(e)[:120]}，{len(raw)} bytes），先跳過"); continue
        bars = ticks_to_15m(rows)
        if not bars:
            print("沒有 TX 成交", fn); continue
        write_bars(td, bars)
        state["done"][fn] = {"bars": len(bars), "size": len(raw), "at": datetime.utcnow().isoformat() + "Z",
                             "sessions": sorted({b[7] for b in bars})}
        changed += 1
        print(fn, len(rows), "ticks ->", len(bars), "bars")
    try:                                    # 期交所的檔案抓不到時，用備援行情補上已經收盤的盤別（tools/txalt.py）
        sys.path.insert(0, os.path.join(ROOT, "tools"))
        import txalt
        alt = txalt.fill(BARS, state["done"])
        if alt:
            changed += len(alt); warn("備援行情補上：" + "；".join(alt))
    except Exception as e:  # noqa
        warn(f"備援行情也失敗（{type(e).__name__}: {str(e)[:150]}）")
    b15 = add_ma(load_all_15m())
    b60 = add_ma(to_60m(b15))
    write_csv(os.path.join(DATA, "tx_15m.csv"), b15)
    write_csv(os.path.join(DATA, "tx_60m.csv"), b60)
    import analyze
    snap = analyze.snapshot(b15, b60)
    snap["files"] = sorted(state["done"])[-5:]
    import foreign
    foreign.attach(snap)
    json.dump(snap, open(os.path.join(DATA, "latest.json"), "w"), ensure_ascii=False, indent=1)
    json.dump(state, open(state_p, "w"), ensure_ascii=False, indent=1)
    print("changed", changed, "bars15", len(b15), "last", b15[-1]["t"] if b15 else None)


if __name__ == "__main__":
    try:
        main()
    except Exception as e:  # noqa
        print(f"::error title=fetch.py::{type(e).__name__}: {str(e)[:300]}")
        raise
