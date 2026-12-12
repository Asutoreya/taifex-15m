"""一次性研究：抓台指選擇權資料，存 data/research/。
- opt_inst.csv：FinMind TaiwanOptionInstitutionalInvestors（TXO 三大法人買賣權未平倉），備援期交所 callsAndPutsDateDown
- pcr.csv：期交所 Put/Call Ratio（pcRatioDown）"""
import csv, json, os, time, urllib.request, urllib.parse
from datetime import date

UA = {"User-Agent": "Mozilla/5.0"}
os.makedirs("data/research", exist_ok=True)


def get(url, data=None):
    body = urllib.parse.urlencode(data).encode() if data else None
    return urllib.request.urlopen(urllib.request.Request(url, data=body, headers=UA), timeout=90).read()


def months(y0=2017):
    t = date.today()
    for y in range(y0, t.year + 1):
        for m in range(1, 13):
            if (y, m) > (t.year, t.month):
                return
            e = date(y + (m == 12), m % 12 + 1, 1)
            yield date(y, m, 1), min(date.fromordinal(e.toordinal() - 1), t)


# 1) FinMind 選擇權三大法人
rows = []
try:
    for y in range(2017, date.today().year + 1):
        u = ("https://api.finmindtrade.com/api/v4/data?dataset=TaiwanOptionInstitutionalInvestors"
             f"&data_id=TXO&start_date={y}-01-01&end_date={y}-12-31")
        j = json.loads(get(u))
        print("finmind", y, j.get("status"), j.get("msg"), len(j.get("data", [])))
        rows += j.get("data", [])
        time.sleep(2)
except Exception as e:
    print("finmind err", e)
if rows:
    keys = list(rows[0].keys())
    with open("data/research/opt_inst.csv", "w", newline="") as f:
        w = csv.DictWriter(f, keys); w.writeheader(); w.writerows(rows)

# 1b) 期交所 選擇權三大法人（備援，原始文字）
if not rows:
    out = []
    for a, b in months():
        try:
            t = get("https://www.taifex.com.tw/cht/3/callsAndPutsDateDown",
                    {"queryStartDate": a.strftime("%Y/%m/%d"), "queryEndDate": b.strftime("%Y/%m/%d"), "commodityId": "TXO"})
            txt = t.decode("big5", "replace")
            lines = txt.strip().splitlines()
            out += lines[1:] if out else lines
            print("taifex inst", a, len(lines))
        except Exception as e:
            print("taifex inst err", a, e)
        time.sleep(1)
    open("data/research/opt_inst_taifex.csv", "w").write("\n".join(out))

# 2) 期交所 Put/Call Ratio
out = []
for a, b in months():
    try:
        t = get("https://www.taifex.com.tw/cht/3/pcRatioDown",
                {"down_type": "", "queryStartDate": a.strftime("%Y/%m/%d"), "queryEndDate": b.strftime("%Y/%m/%d")})
        txt = t.decode("big5", "replace")
        lines = [l for l in txt.strip().splitlines() if l.strip()]
        if not out:
            print("pcr head", lines[:2])
            out += lines
        else:
            out += lines[1:]
        print("pcr", a, len(lines))
    except Exception as e:
        print("pcr err", a, e)
    time.sleep(1)
open("data/research/pcr.csv", "w").write("\n".join(out))
