"""試期交所三大法人期貨各種查詢方式能回到多早（研究用，只印結果）。"""
import urllib.parse, urllib.request, re
H = {"User-Agent": "Mozilla/5.0", "Content-Type": "application/x-www-form-urlencoded"}
def go(label, url, data=None):
    try:
        req = urllib.request.Request(url, data=urllib.parse.urlencode(data).encode() if data else None,
                                     headers={**H, "Referer": "https://www.taifex.com.tw/cht/3/futContractsDate"})
        with urllib.request.urlopen(req, timeout=40) as r:
            b = r.read()
        for enc in ("utf-8", "big5"):
            try: t = b.decode(enc); break
            except Exception: t = b.decode("big5", "replace")
        t2 = re.sub(r"<script.*?</script>|<style.*?</style>", " ", t, flags=re.S)
        t2 = re.sub(r"<[^>]+>", " ", t2); t2 = re.sub(r"\s+", " ", t2)
        hit = "外資" in t
        i = t2.find("外資")
        print(f"### {label}: {len(b)}B 外資={hit} alert={re.findall(r'alert\((.{0,80})', t)[:1]}")
        print("   ", (t2[max(0, i - 300): i + 500] if i >= 0 else t2[:400]))
    except Exception as ex:
        print(f"### {label}: ERR {ex!r}"[:300])
B = "https://www.taifex.com.tw/cht/3/"
for d in ("2024/01/02", "2021/01/04", "2018/01/02", "2014/01/02", "2010/01/04", "2007/07/02"):
    go(f"Down {d}", B + "futContractsDateDown", {"queryStartDate": d, "queryEndDate": d, "commodityId": "TXF"})
    go(f"View {d}", B + "futContractsDate", {"queryType": "1", "goDay": "", "doQuery": "1", "dateaddcnt": "", "queryDate": d, "commodityId": "TXF"})
go("totalTable 2010", B + "totalTableDate", {"queryType": "1", "doQuery": "1", "queryDate": "2010/01/04"})
go("DL page", B + "dlFutContractsDateView")
