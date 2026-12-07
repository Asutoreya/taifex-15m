"""在 GitHub Actions 上測試小那（MNQ／NQ）15 分K 的免費來源。結果寫到 data/probe_nq.json。"""
import json, os, time, urllib.request

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36",
      "Accept": "application/json, text/plain, text/csv, */*"}
out = {"at": time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime()) + "Z", "tests": []}


def call(name, url):
    rec = {"name": name, "url": url}
    t0 = time.time()
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
            raw = r.read().decode("utf-8", "replace")
            rec.update(status=r.status, len=len(raw), head=raw[:1500])
            try:
                j = json.loads(raw)
                res = j["chart"]["result"][0]
                ts = res.get("timestamp") or []
                q = res["indicators"]["quote"][0]
                rec["yahoo"] = {"bars": len(ts), "first": ts[:1], "last": ts[-3:], "lastClose": (q.get("close") or [])[-3:],
                                "meta": {k: res["meta"].get(k) for k in ("symbol", "exchangeName", "regularMarketPrice",
                                                                         "regularMarketTime", "dataGranularity", "currentTradingPeriod")}}
            except Exception:
                pass
    except Exception as e:
        rec["error"] = repr(e)[:300]
        try:
            rec["errbody"] = e.read().decode("utf-8", "replace")[:300]
        except Exception:
            pass
    rec["ms"] = int((time.time() - t0) * 1000)
    out["tests"].append(rec)


for host in ("query1", "query2"):
    for sym in ("MNQ%3DF", "NQ%3DF"):
        call(f"yahoo_{host}_{sym}", f"https://{host}.finance.yahoo.com/v8/finance/chart/{sym}?interval=15m&range=5d&includePrePost=true")
call("yahoo_60d_15m", "https://query1.finance.yahoo.com/v8/finance/chart/NQ%3DF?interval=15m&range=60d")
call("stooq_nq_5m", "https://stooq.com/q/d/l/?s=nq.f&i=5")
call("stooq_nq_d", "https://stooq.com/q/d/l/?s=nq.f&i=d")
call("cnbc_quote", "https://quote.cnbc.com/quote-html-webservice/restQuote/symbolType/symbol?symbols=%40NQ.1&requestMethod=itv&noform=1&partnerId=2&fund=1&exthrs=1&output=json")

os.makedirs("data", exist_ok=True)
json.dump(out, open("data/probe_nq.json", "w"), ensure_ascii=False, indent=1)
for t in out["tests"]:
    print(t["name"], t.get("status"), t.get("len"), (t.get("yahoo") or {}).get("bars"), t.get("error", "")[:100])
