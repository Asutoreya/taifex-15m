"""一次性：抓長期歷史K線給「各週期型態勝率排行」研究用，寫到 data/hist/。
Claude 雲端連不到期交所／Yahoo，所以由 GitHub Actions（hist.yml）執行。

  nq_15m.csv / nq_30m.csv  Yahoo MNQ=F（15m、30m 最多 60 天）
  nq_60m.csv               Yahoo MNQ=F 60m（最多 730 天）
  nq_1d.csv                Yahoo NQ=F 日K（2000 年起；小那 2019 才上市，價格同一指數）
  tx_1d.csv                期交所「期貨每日交易行情」TX 一般交易時段，每天取成交量最大的月份契約
  log.json                 每個來源的結果；另外試 FinMind 台指逐筆、Yahoo ^TWII 分K 能不能用
"""
import csv, io, json, os, re, sys, time, urllib.parse, urllib.request
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "hist")
TPE = ZoneInfo("Asia/Taipei")
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36",
      "Accept": "*/*"}
log = {"at": datetime.utcnow().isoformat() + "Z"}
os.makedirs(OUT, exist_ok=True)


def get(url, data=None, tries=3, headers=None):
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, data=data, headers={**UA, **(headers or {})})
            with urllib.request.urlopen(req, timeout=90) as r:
                return r.read()
        except Exception as e:  # noqa
            last = e
            time.sleep(3 * (i + 1))
    raise last


def write(name, rows):
    with open(os.path.join(OUT, name), "w", newline="") as f:
        w = csv.writer(f); w.writerow(["time", "open", "high", "low", "close", "volume"]); w.writerows(rows)


def yahoo(sym, interval, rng, name, daily=False):
    """rng="max" 時 Yahoo 會自動改成月K，所以日K用 period1/period2 指定區間。"""
    try:
        res = None
        for host in ("query1", "query2"):
            try:
                url = (f"https://{host}.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(sym)}"
                       + (f"?interval={interval}&period1=946684800&period2={int(time.time())}" if rng == "max" else
                        f"?interval={interval}&range={rng}&includePrePost=true"))
                res = json.loads(get(url))["chart"]["result"][0]
                break
            except Exception as e:  # noqa
                log[name + "_err_" + host] = repr(e)[:300]
        q = res["indicators"]["quote"][0]
        rows = []
        for i, ts in enumerate(res["timestamp"]):
            o, h, l, c, v = (q[k][i] for k in ("open", "high", "low", "close", "volume"))
            if None in (o, h, l, c):
                continue
            dt = datetime.fromtimestamp(ts, TPE)
            if daily:
                dt = datetime.fromtimestamp(ts + res["meta"].get("gmtoffset", 0), ZoneInfo("UTC"))
            rows.append([dt.strftime("%Y-%m-%d" if daily else "%Y-%m-%d %H:%M"), round(o, 2), round(h, 2), round(l, 2), round(c, 2), int(v or 0)])
        write(name, rows)
        log[name] = {"sym": sym, "n": len(rows), "from": rows[0][0], "to": rows[-1][0],
                     "zeroVol": sum(1 for r in rows if not r[5])}
    except Exception as e:  # noqa
        log[name] = {"error": repr(e)[:300]}


def taifex_daily(start=date(2008, 1, 1)):
    """TX 一般交易時段日K。每次查一個月。"""
    rows = {}
    d = start
    errs = 0
    while d <= date.today():
        e = (date(d.year + (d.month == 12), d.month % 12 + 1, 1) - timedelta(days=1))
        body = urllib.parse.urlencode({"down_type": "1", "commodity_id": "TX", "commodity_id2": "",
                                       "queryStartDate": d.strftime("%Y/%m/%d"), "queryEndDate": e.strftime("%Y/%m/%d")}).encode()
        try:
            raw = get("https://www.taifex.com.tw/cht/3/futDataDown", data=body,
                      headers={"Content-Type": "application/x-www-form-urlencoded",
                               "Referer": "https://www.taifex.com.tw/cht/3/futDailyMarketView"})
            txt = raw.decode("big5", "replace")
            rdr = list(csv.reader(io.StringIO(txt)))
            if d == start:
                log["tx_1d_header"] = rdr[0] if rdr else None
            for r in rdr[1:]:
                if len(r) < 10:
                    continue
                r = [x.strip() for x in r]
                if r[1] != "TX" or "/" in r[2] or "W" in r[2]:
                    continue
                ses = r[17] if len(r) > 17 else "一般"
                if ses and ses != "一般":
                    continue
                try:
                    o, h, l, c, v = float(r[3]), float(r[4]), float(r[5]), float(r[6]), int(float(r[9]))
                except ValueError:
                    continue
                k = r[0].replace("/", "-")
                if k not in rows or v > rows[k][5]:
                    rows[k] = [k, o, h, l, c, v, r[2]]
        except Exception as ex:  # noqa
            errs += 1
            log.setdefault("tx_1d_errs", []).append(f"{d}: {repr(ex)[:200]}")
        d = e + timedelta(days=1)
        time.sleep(0.6)
    out = [rows[k][:6] for k in sorted(rows)]
    write("tx_1d.csv", out)
    log["tx_1d"] = {"n": len(out), "from": out[0][0] if out else None, "to": out[-1][0] if out else None, "errs": errs}


def finmind_probe():
    for ds, extra in (("TaiwanFuturesTick", "&start_date=2025-06-03"),
                      ("TaiwanFuturesDaily", "&start_date=2025-06-02&end_date=2025-06-03")):
        try:
            raw = get(f"https://api.finmindtrade.com/api/v4/data?dataset={ds}&data_id=TX{extra}", tries=1)
            j = json.loads(raw)
            log["finmind_" + ds] = {"status": j.get("status"), "msg": j.get("msg"), "n": len(j.get("data", [])),
                                    "head": j.get("data", [])[:3]}
        except Exception as e:  # noqa
            body = ""
            try:
                body = e.read().decode()[:300]
            except Exception:  # noqa
                pass
            log["finmind_" + ds] = {"error": repr(e)[:200], "body": body}


def taifex_inst(start=date(2008, 1, 1)):
    """三大法人期貨（台指 TXF、小台 MXF）每日交易與未平倉，期交所「三大法人-區分各期貨契約」下載，一次查一個月。
    原樣存所有欄位到 inst_fut.csv（第一列是期交所的欄名）。"""
    header, rows, errs = None, [], 0
    for cid in ("TXF", "MXF"):
        d = start
        while d <= date.today():
            e = (date(d.year + (d.month == 12), d.month % 12 + 1, 1) - timedelta(days=1))
            body = urllib.parse.urlencode({"queryStartDate": d.strftime("%Y/%m/%d"), "queryEndDate": e.strftime("%Y/%m/%d"),
                                           "commodityId": cid}).encode()
            try:
                raw = get("https://www.taifex.com.tw/cht/3/futContractsDateDown", data=body,
                          headers={"Content-Type": "application/x-www-form-urlencoded",
                                   "Referer": "https://www.taifex.com.tw/cht/3/futContractsDate"})
                txt = raw.decode("big5", "replace")
                rdr = [r for r in csv.reader(io.StringIO(txt)) if r]
                if rdr and header is None and len(rdr[0]) > 5:
                    header = [x.strip() for x in rdr[0]]
                    log["inst_header"] = header
                if d == start:
                    log["inst_sample_" + cid] = txt[:600]
                for r in rdr[1:]:
                    if len(r) > 5 and re.match(r"\d{4}/\d{1,2}/\d{1,2}", r[0].strip()):
                        rows.append([x.strip() for x in r])
            except Exception as ex:  # noqa
                errs += 1
                log.setdefault("inst_errs", []).append(f"{cid} {d}: {repr(ex)[:200]}")
            d = e + timedelta(days=1)
            time.sleep(0.6)
    with open(os.path.join(OUT, "inst_fut.csv"), "w", newline="") as f:
        w = csv.writer(f)
        if header:
            w.writerow(header)
        w.writerows(rows)
    log["inst_fut"] = {"n": len(rows), "from": rows[0][0] if rows else None, "to": rows[-1][0] if rows else None, "errs": errs}


def finmind_inst_all(start_year=2008):
    """FinMind 免費資料集 TaiwanFuturesInstitutionalInvestors：台指 TX、小台 MTX 三大法人每日交易與未平倉，一次一年。
    原樣存成 inst_fm.csv（FinMind 的欄名）。"""
    rows, keys, errs = [], None, 0
    for did in ("TX", "MTX"):
        for y in range(start_year, date.today().year + 1):
            url = ("https://api.finmindtrade.com/api/v4/data?dataset=TaiwanFuturesInstitutionalInvestors"
                   f"&data_id={did}&start_date={y}-01-01&end_date={y}-12-31")
            try:
                j = json.loads(get(url, tries=2))
                data = j.get("data", [])
                if j.get("status") != 200:
                    log.setdefault("inst_fm_msg", []).append(f"{did} {y}: {j.get('msg')}")
                for r in data:
                    if keys is None:
                        keys = list(r.keys())
                    rows.append(r)
            except Exception as ex:  # noqa
                errs += 1
                log.setdefault("inst_fm_errs", []).append(f"{did} {y}: {repr(ex)[:200]}")
            time.sleep(1.5)
    if keys:
        with open(os.path.join(OUT, "inst_fm.csv"), "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=keys, extrasaction="ignore"); w.writeheader(); w.writerows(rows)
    log["inst_fm"] = {"n": len(rows), "keys": keys, "errs": errs, "head": rows[:3]}


def finmind_inst():
    """備援：FinMind 免費的期貨三大法人（TX），抓一小段確認格式。"""
    try:
        j = json.loads(get("https://api.finmindtrade.com/api/v4/data?dataset=TaiwanFuturesInstitutionalInvestors"
                           "&data_id=TX&start_date=2024-01-02&end_date=2024-01-05", tries=1))
        log["finmind_inst"] = {"status": j.get("status"), "msg": j.get("msg"), "n": len(j.get("data", [])), "head": j.get("data", [])[:4]}
    except Exception as e:  # noqa
        log["finmind_inst"] = {"error": repr(e)[:200]}


if __name__ == "__main__":
    if sys.argv[1:] == ["inst"]:   # 只抓三大法人期貨
        old = os.path.join(OUT, "log.json")
        if os.path.exists(old):
            log.update({k: v for k, v in json.load(open(old)).items() if k not in log})
        finmind_inst_all()
        json.dump(log, open(os.path.join(OUT, "log.json"), "w"), ensure_ascii=False, indent=1)
        print(json.dumps({k: log.get(k) for k in ("inst_fut", "inst_header", "finmind_inst")}, ensure_ascii=False, indent=1)[:3000])
        sys.exit(0)
    if sys.argv[1:] == ["sox"]:   # 費半指數日K（研究：外資訊號拿來做費半）
        old = os.path.join(OUT, "log.json")
        if os.path.exists(old):
            log.update({k: v for k, v in json.load(open(old)).items() if k not in log})
        yahoo("^SOX", "1d", "max", "sox_1d.csv", daily=True)
        yahoo("SOXX", "1d", "max", "soxx_1d.csv", daily=True)
        json.dump(log, open(os.path.join(OUT, "log.json"), "w"), ensure_ascii=False, indent=1)
        print(json.dumps({k: log.get(k) for k in ("sox_1d.csv", "soxx_1d.csv")}, ensure_ascii=False))
        sys.exit(0)
    if sys.argv[1:] == ["nq1d"]:   # 只補抓小那日K
        old = os.path.join(OUT, "log.json")
        if os.path.exists(old):
            log.update({k: v for k, v in json.load(open(old)).items() if k not in log})
        yahoo("NQ=F", "1d", "max", "nq_1d.csv", daily=True)
        json.dump(log, open(os.path.join(OUT, "log.json"), "w"), ensure_ascii=False, indent=1)
        sys.exit(0)
    yahoo("MNQ=F", "15m", "60d", "nq_15m.csv")
    yahoo("MNQ=F", "30m", "60d", "nq_30m.csv")
    yahoo("MNQ=F", "60m", "730d", "nq_60m.csv")
    yahoo("NQ=F", "1d", "max", "nq_1d.csv", daily=True)
    yahoo("^TWII", "60m", "730d", "twii_60m.csv")
    finmind_probe()
    taifex_daily()
    json.dump(log, open(os.path.join(OUT, "log.json"), "w"), ensure_ascii=False, indent=1)
    print(json.dumps(log, ensure_ascii=False, indent=1)[:4000])
