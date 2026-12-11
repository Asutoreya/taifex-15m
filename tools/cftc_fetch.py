"""CFTC 交易者分類持倉報告（Traders in Financial Futures，期貨部分）歷史：那斯達克100、標普500、道瓊、羅素（研究用）。
來源 https://www.cftc.gov/files/dea/history/：fin_fut_txt_2006_2016.zip ＋ fut_fin_txt_YYYY.zip（2017～今年）。
輸出 data/hist/cftc_tff.csv：原始欄位中我們要的部分（每週二部位、週五公布）。"""
import csv, io, json, os, sys, urllib.request, zipfile
from datetime import date

OUT = os.path.join("data", "hist")
UA = {"User-Agent": "Mozilla/5.0"}
KEEP = ("NASDAQ", "S&P 500", "DJIA", "DOW JONES", "RUSSELL")
COLS = ["Market_and_Exchange_Names", "Report_Date_as_YYYY-MM-DD", "CFTC_Contract_Market_Code", "Open_Interest_All",
        "Dealer_Positions_Long_All", "Dealer_Positions_Short_All", "Asset_Mgr_Positions_Long_All", "Asset_Mgr_Positions_Short_All",
        "Lev_Money_Positions_Long_All", "Lev_Money_Positions_Short_All", "Other_Rept_Positions_Long_All", "Other_Rept_Positions_Short_All",
        "NonRept_Positions_Long_All", "NonRept_Positions_Short_All"]


def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120) as r:
        return r.read()


def rows_from_zip(b, log, name):
    z = zipfile.ZipFile(io.BytesIO(b))
    out = []
    for fn in z.namelist():
        txt = z.read(fn).decode("latin-1")
        rd = csv.DictReader(io.StringIO(txt))
        flds = rd.fieldnames or []
        log.setdefault("fields_" + name, flds[:20])
        # 欄名大小寫／底線在不同年份可能不同：建一個正規化對照
        norm = {f.strip().lower().replace(" ", "_"): f for f in flds}
        def col(c):
            return norm.get(c.lower())
        dcol = col("Report_Date_as_YYYY-MM-DD") or next((f for f in flds if "yyyy-mm-dd" in f.lower()), None)
        for r in rd:
            nm = r.get(col("Market_and_Exchange_Names") or "", "")
            if not any(k in nm.upper() for k in KEEP):
                continue
            row = {}
            for c in COLS:
                k = dcol if c.startswith("Report_Date") else col(c)
                row[c] = (r.get(k) or "").strip() if k else ""
            out.append(row)
    return out


def main():
    os.makedirs(OUT, exist_ok=True)
    log, rows = {}, []
    base = "https://www.cftc.gov/files/dea/history/"
    files = ["fin_fut_txt_2006_2016.zip"] + [f"fut_fin_txt_{y}.zip" for y in range(2017, date.today().year + 1)]
    for fn in files:
        try:
            got = rows_from_zip(get(base + fn), log, fn)
            rows += got
            log[fn] = len(got)
        except Exception as e:  # noqa
            log[fn] = "ERR " + repr(e)[:200]
        print(fn, log[fn], flush=True)
    seen, uniq = set(), []
    for r in rows:
        k = (r["Report_Date_as_YYYY-MM-DD"], r["CFTC_Contract_Market_Code"])
        if k not in seen:
            seen.add(k); uniq.append(r)
    uniq.sort(key=lambda r: (r["CFTC_Contract_Market_Code"], r["Report_Date_as_YYYY-MM-DD"]))
    with open(os.path.join(OUT, "cftc_tff.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLS); w.writeheader(); w.writerows(uniq)
    mk = {}
    for r in uniq:
        m = mk.setdefault((r["CFTC_Contract_Market_Code"], r["Market_and_Exchange_Names"]), [r["Report_Date_as_YYYY-MM-DD"], r["Report_Date_as_YYYY-MM-DD"], 0])
        m[1] = r["Report_Date_as_YYYY-MM-DD"]; m[2] += 1
    log["markets"] = {f"{c} {n}": v for (c, n), v in mk.items()}
    json.dump(log, open(os.path.join(OUT, "cftc_log.json"), "w"), ensure_ascii=False, indent=1)
    print(json.dumps(log["markets"], ensure_ascii=False, indent=1)[:4000])


if __name__ == "__main__":
    main()
