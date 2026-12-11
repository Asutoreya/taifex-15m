"""期交所「三大法人-區分各期貨契約」補 2007～2018 外資台指期／小台未平倉（研究用）。
用法：python tools/inst_hist.py 2010 → data/hist/inst_tw/2010.csv（date,tx_long,tx_short,mtx_long,mtx_short）
一次查一個月、每次 timeout 40 秒、重試 3 次；失敗的月份記在 .err.json，不中斷。"""
import csv, json, os, sys, time, urllib.parse, urllib.request
from datetime import date, timedelta

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import foreign as F  # noqa: E402

URL = "https://www.taifex.com.tw/cht/3/futContractsDateDown"
HDR = {"User-Agent": "Mozilla/5.0", "Content-Type": "application/x-www-form-urlencoded",
       "Referer": "https://www.taifex.com.tw/cht/3/futContractsDate"}


def month(y, m, cid):
    s = date(y, m, 1)
    e = date(y + (m == 12), m % 12 + 1, 1) - timedelta(days=1)
    body = urllib.parse.urlencode({"queryStartDate": s.strftime("%Y/%m/%d"), "queryEndDate": e.strftime("%Y/%m/%d"),
                                   "commodityId": cid}).encode()
    last = None
    for i in range(3):
        try:
            t0 = time.time()
            with urllib.request.urlopen(urllib.request.Request(URL, data=body, headers=HDR), timeout=40) as r:
                txt = r.read().decode("big5", "replace")
            print(f"{cid} {y}-{m:02d} {time.time() - t0:.1f}s {len(txt)}B", flush=True)
            try:
                return F.parse_taifex(txt, cid), txt[:300]
            except Exception as ex:  # noqa
                print("PARSE", repr(ex)[:300], "BODY", txt[:900].replace("\n", " | "), flush=True)
                raise
        except Exception as ex:  # noqa
            last = ex
            time.sleep(5 * (i + 1))
    raise last


def main(y):
    out_dir = os.path.join("data", "hist", "inst_tw")
    os.makedirs(out_dir, exist_ok=True)
    parts, errs, sample = {"TXF": {}, "MXF": {}}, [], {}
    for cid in parts:
        for m in range(1, 13):
            if date(y, m, 1) > date.today():
                break
            try:
                got, smp = month(y, m, cid)
                parts[cid].update(got)
                if not got:
                    sample[f"{cid}-{m}"] = smp
            except Exception as ex:  # noqa
                errs.append(f"{cid} {y}-{m:02d}: {repr(ex)[:200]}")
            time.sleep(0.5)
    days = sorted(set(parts["TXF"]) | set(parts["MXF"]))
    with open(os.path.join(out_dir, f"{y}.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["date", "tx_long", "tx_short", "mtx_long", "mtx_short"])
        for d in days:
            tx = parts["TXF"].get(d, ("", "")); mt = parts["MXF"].get(d, ("", ""))
            w.writerow([d, *tx, *mt])
    with open(os.path.join(out_dir, f"{y}.err.json"), "w") as f:
        json.dump({"year": y, "days": len(days), "tx": len(parts["TXF"]), "mtx": len(parts["MXF"]), "errs": errs,
                   "emptySamples": sample}, f, ensure_ascii=False, indent=1)
    print(y, "days", len(days), "errs", len(errs))


if __name__ == "__main__":
    main(int(sys.argv[1]))
