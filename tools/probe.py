"""在 GitHub Actions 上測試盤中報價端點能不能用、回傳格式為何。結果寫到 data/probe.json。"""
import json, os, time, urllib.request, urllib.parse

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36",
      "Accept": "application/json, text/plain, */*"}
MIS = "https://mis.taifex.com.tw/futures/api/"
out = {"at": time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime()) + "Z", "tests": []}


def call(name, url, body=None, extra=None):
    h = dict(UA)
    if extra:
        h.update(extra)
    data = None
    if body is not None:
        data = json.dumps(body).encode()
        h["Content-Type"] = "application/json"
        h["Origin"] = "https://mis.taifex.com.tw"
        h["Referer"] = "https://mis.taifex.com.tw/futures/RegularSession/EquityIndices/FuturesDomestic/"
    t0 = time.time()
    rec = {"name": name, "url": url, "body": body}
    try:
        req = urllib.request.Request(url, data=data, headers=h)
        with urllib.request.urlopen(req, timeout=30) as r:
            raw = r.read()
            rec["status"] = r.status
            rec["len"] = len(raw)
            txt = raw.decode("utf-8", "replace")
            rec["head"] = txt[:3000]
            rec["tail"] = txt[-1500:] if len(txt) > 3000 else ""
    except Exception as e:
        rec["error"] = repr(e)[:500]
        try:
            rec["errbody"] = e.read().decode("utf-8", "replace")[:800]
        except Exception:
            pass
    rec["ms"] = int((time.time() - t0) * 1000)
    out["tests"].append(rec)
    return rec


def ql(mt):
    return {"MarketType": mt, "SymbolType": "F", "KindID": "1", "CID": "TXF", "ExpireMonth": "", "RowSize": "全部",
            "PageNo": "", "SortColumn": "", "AscDesc": "A"}


r0 = call("quoteList_day", MIS + "getQuoteList", ql("0"))
call("quoteList_night", MIS + "getQuoteList", ql("1"))
# 從清單找近月代號
sym = None
try:
    j = json.loads(r0.get("head", "") + r0.get("tail", "")) if r0.get("len", 0) <= 3000 else None
except Exception:
    j = None
try:
    req = urllib.request.Request(MIS + "getQuoteList", data=json.dumps(ql("0")).encode(),
                                 headers={**UA, "Content-Type": "application/json"})
    j = json.loads(urllib.request.urlopen(req, timeout=30).read())
    for q in j["RtData"]["QuoteList"]:
        s = q.get("SymbolID", "")
        if s.startswith("TXF") and "/" not in s and not s.startswith("TXF-"):
            sym = s; break
except Exception as e:
    out["symErr"] = repr(e)
out["sym"] = sym
s = sym or "TXFL6-F"
sn = s.replace("-F", "-M")
for nm in ["getQuoteDetail"]:
    call(nm, MIS + nm, {"SymbolID": [s]})
    call(nm + "_night", MIS + nm, {"SymbolID": [sn]})
for nm in ["getChartData1M", "getChartData", "getTickData", "getChartData1D"]:
    call(nm, MIS + nm, {"SymbolID": s})
    call(nm + "_night", MIS + nm, {"SymbolID": sn})
ys = urllib.parse.quote('["WTX&"]')
call("yahooTW_tick", f"https://tw.stock.yahoo.com/_td-stock/api/resource/FinanceChartService.ApacCharts;symbols={ys};type=tick?bkt=&device=desktop&lang=zh-Hant-TW&region=TW")
call("yahooTW_5m", f"https://tw.stock.yahoo.com/_td-stock/api/resource/FinanceChartService.ApacCharts;period=5m;symbols={ys}?lang=zh-Hant-TW&region=TW")
call("yahooQ_chart", "https://query1.finance.yahoo.com/v8/finance/chart/WTX%26?interval=1m&range=1d")

os.makedirs("data", exist_ok=True)
json.dump(out, open("data/probe.json", "w"), ensure_ascii=False, indent=1)
for t in out["tests"]:
    print(t["name"], t.get("status"), t.get("len"), t.get("error", "")[:120])
