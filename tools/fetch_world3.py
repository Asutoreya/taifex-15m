"""一次性研究（補充）：FRED 以外的官方來源補利率與金融情勢，並探測期交所舊資料的正確抓法。
用法：python tools/fetch_world3.py GROUP   輸出 world_tmp/GROUP/
treasury：美國財政部每日殖利率曲線（1990～）與國庫券利率；nyfed：紐約聯準會有效利率與目標區間（2000～）；
chifed：芝加哥聯準會 NFCI；epu：每日經濟政策不確定性；cboe：VIX 期限結構；tfprobe：期交所各種舊資料抓法各試一次、存完整回應。
"""
import csv, io, json, os, sys, time, urllib.parse, urllib.request
from datetime import date, datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fetch_world2 as F   # noqa: E402  共用 get／save／err／dump（以 GROUP 參數決定輸出資料夾）

G = F.G
OUT = F.OUT


def raw_save(name, data):
    with open(os.path.join(OUT, name), "wb") as f:
        f.write(data)
    F.MAN["files"][name] = {"bytes": len(data)}
    F.dump()


def treasury():
    for typ, tag in (("daily_treasury_yield_curve", "ust_curve"), ("daily_treasury_bill_rates", "ust_bill")):
        hdr, rows = None, []
        for y in range(1990 if tag == "ust_curve" else 2002, date.today().year + 1):
            if F.left() < 30:
                F.err("budget", y); break
            u = (f"https://home.treasury.gov/resource-center/data-chart-center/interest-rates/daily-treasury-rates.csv/{y}/all"
                 f"?type={typ}&field_tdr_date_value={y}&page&_format=csv")
            try:
                rd = list(csv.reader(io.StringIO(F.get(u).decode("utf-8-sig", "replace"))))
                if not rd:
                    continue
                if hdr is None:
                    hdr = rd[0]
                idx = {h: i for i, h in enumerate(rd[0])}
                for r in rd[1:]:
                    rows.append([r[idx[h]] if h in idx and idx[h] < len(r) else "" for h in hdr])
                print(tag, y, len(rd) - 1, flush=True)
            except Exception as e:  # noqa
                F.err(f"{tag} {y}", e)
            time.sleep(0.5)
        if hdr:
            def k(r):
                try:
                    return datetime.strptime(r[0], "%m/%d/%Y").strftime("%Y-%m-%d")
                except ValueError:
                    return r[0]
            rows = sorted(([k(r)] + r[1:] for r in rows), key=lambda r: r[0])
            F.save(f"{tag}.csv", ["date"] + hdr[1:], rows)


def nyfed():
    rows = []
    for y in range(2000, date.today().year + 1):
        if F.left() < 30:
            break
        u = f"https://markets.newyorkfed.org/api/rates/unsecured/effr/search.json?startDate={y}-01-01&endDate={y}-12-31"
        try:
            j = json.loads(F.get(u))
            for x in j.get("refRates", []):
                rows.append([x.get("effectiveDate"), x.get("percentRate"), x.get("targetRateFrom"), x.get("targetRateTo")])
            print("effr", y, len(j.get("refRates", [])), flush=True)
        except Exception as e:  # noqa
            F.err(f"effr {y}", e)
        time.sleep(0.5)
    if rows:
        F.save("nyfed_effr.csv", ["date", "effr", "target_from", "target_to"], sorted(rows))


def chifed():
    for u, name in (("https://www.chicagofed.org/-/media/publications/nfci/nfci-data-series-csv.csv", "nfci.csv"),):
        try:
            raw_save(name, F.get(u, timeout=60, hard=120))
        except Exception as e:  # noqa
            F.err(name, e)


def epu():
    for u, name in (("https://www.policyuncertainty.com/media/All_Daily_Policy_Data.csv", "epu_daily.csv"),
                    ("https://www.policyuncertainty.com/media/Global_Policy_Uncertainty_Data.xlsx", "epu_global.xlsx")):
        try:
            raw_save(name, F.get(u, timeout=60, hard=150))
        except Exception as e:  # noqa
            F.err(name, e)


def cboe():
    for s in ("VIX", "VIX3M", "VIX9D", "VVIX", "SKEW", "VIX6M"):
        try:
            raw_save(f"cboe_{s}.csv", F.get(f"https://cdn.cboe.com/api/global/us_indices/daily_prices/{s}_History.csv"))
        except Exception as e:  # noqa
            F.err("cboe " + s, e)
        time.sleep(0.5)


def tfprobe():
    TF = "https://www.taifex.com.tw/cht/3/"
    H = {"Content-Type": "application/x-www-form-urlencoded"}
    tries = [
        ("futContractsDateDown", dict(queryStartDate="2015/01/01", queryEndDate="2015/01/31", commodityId="TXF")),
        ("futContractsDateDown", dict(queryStartDate="2018/06/01", queryEndDate="2018/06/30", commodityId="TXF")),
        ("futContractsDateDown", dict(queryStartDate="2024/01/01", queryEndDate="2024/01/31", commodityId="TXF")),
        ("futContractsDateDown", dict(queryStartDate="2025/12/01", queryEndDate="2025/12/31", commodityId="TXF")),
        ("futContractsDate", dict(queryType="1", goDay="", doQuery="1", dateaddcnt="", queryDate="2015/01/05", commodityId="TXF")),
        ("futContractsDate", dict(queryType="1", goDay="", doQuery="1", dateaddcnt="", queryDate="2010/01/05", commodityId="TXF")),
        ("futContractsDate", dict(queryType="1", goDay="", doQuery="1", dateaddcnt="", queryDate="2025/12/05", commodityId="TXF")),
        ("callsAndPutsDateDown", dict(queryStartDate="2025/12/01", queryEndDate="2025/12/31", commodityId="TXO")),
        ("callsAndPutsDateDown", dict(queryStartDate="2015/01/01", queryEndDate="2015/01/31", commodityId="TXO")),
        ("callsAndPutsDateDown", dict(queryStartDate="2015/01/01", queryEndDate="2015/01/31", commodityId="TXO", down_type="1")),
        ("callsAndPutsDate", dict(queryType="1", goDay="", doQuery="1", dateaddcnt="", queryDate="2015/01/05", commodityId="TXO")),
        ("callsAndPutsDate", dict(queryType="1", goDay="", doQuery="1", dateaddcnt="", queryDate="2025/12/05", commodityId="TXO")),
        ("totalTableDateDown", dict(queryStartDate="2015/01/01", queryEndDate="2015/01/31")),
        ("futAndOptDateDown", dict(queryStartDate="2015/01/01", queryEndDate="2015/01/31")),
    ]
    for k, (page, data) in enumerate(tries):
        t = time.time()
        try:
            raw = F.get(TF + page, data=data, headers=dict(H, Referer=TF + page.replace("Down", "")), tries=1, hard=120, timeout=110)
            txt = raw.decode("big5", "replace")
            with open(os.path.join(OUT, f"probe_{k:02d}_{page}.txt"), "w", encoding="utf-8") as f:
                f.write(json.dumps(data, ensure_ascii=False) + "\n秒數 " + str(round(time.time() - t, 1)) + "\n" + txt[:20000])
            print(k, page, data, round(time.time() - t, 1), "s", len(raw), "bytes", txt[:120].replace("\n", " "), flush=True)
        except Exception as e:  # noqa
            F.err(f"probe {k} {page}", e)
            print(k, page, "ERR", repr(e)[:150], round(time.time() - t, 1), "s", flush=True)
        F.dump()
        time.sleep(1)


GROUPS = {"treasury": treasury, "nyfed": nyfed, "chifed": chifed, "epu": epu, "cboe": cboe, "tfprobe": tfprobe}

if __name__ == "__main__":
    F.dump()
    try:
        GROUPS[G]()
    except Exception as e:  # noqa
        F.err("group " + G, e)
    F.MAN["finished"] = datetime.now(timezone.utc).isoformat()
    F.dump()
    print("檔案", len(F.MAN["files"]), "錯誤", len(F.MAN["errors"]), "請求", F.MAN["req"])
