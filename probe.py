import json,re,time,urllib.request,urllib.parse
UA={"User-Agent":"Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36","Accept-Language":"zh-TW,zh;q=0.9","Accept":"*/*"}
def say(t,x): print(f"::notice title={t}::{str(x)[:900]}")
def get(u,data=None,h=None,t=25):
    r=urllib.request.Request(u,data=data,headers={**UA,**(h or {})})
    with urllib.request.urlopen(r,timeout=t) as q: return q.status,q.read()
def tryit(n,f):
    try: say(n,f())
    except urllib.error.HTTPError as e: say(n,f"HTTP {e.code} server={e.headers.get('Server')} {e.read()[:200]}")
    except Exception as e: say(n,f"{type(e).__name__} {e}")
tryit('ip',lambda:get('https://api.ipify.org')[1])
tryit('taifex list',lambda:(lambda b:re.findall(r'Daily_\d{4}_\d\d_\d\d\.zip',b.decode('utf8','replace'))[:4])(get('https://www.taifex.com.tw/cht/3/dlFutPrevious30DaysSalesData')[1]))
tryit('taifex openapi',lambda:get('https://openapi.taifex.com.tw/v1/DailyMarketReportFut')[1][:300])
tryit('mis',lambda:get('https://mis.taifex.com.tw/futures/api/getQuoteList',json.dumps({"MarketType":"1","SymbolType":"F","KindID":"1","CID":"TXF","ExpireMonth":"","RowSize":"全部","PageNo":"","SortColumn":"","AscDesc":"A"}).encode(),{"Content-Type":"application/json","Origin":"https://mis.taifex.com.tw","Referer":"https://mis.taifex.com.tw/futures/RegularSession/EquityIndices/FuturesDomestic/"})[1][:300])
def fm():
    j=json.loads(get('https://api.finmindtrade.com/api/v4/data?dataset=TaiwanFuturesDaily&data_id=TX&start_date=2026-12-23')[1]); d=[x for x in j.get('data',[]) if x['contract_date'] in('202701','202612')]; return j.get('msg'),len(j.get('data',[])),d[:4]
tryit('finmind futures daily',fm)
def yh():
    u='https://tw.stock.yahoo.com/_td-stock/api/resource/FinanceChartService.ApacLibraCharts;symbols=%5B%22WTX%26%22%5D;type=tick?intl=tw&lang=zh-Hant-TW&region=TW&site=finance&tz=Asia%2FTaipei&returnMeta=true'
    j=json.loads(get(u)[1]); d=j.get('data',j); c=d[0]['chart']; ts=c.get('timestamp') or []; q=c['indicators']['quote'][0]; return {k:c['meta'].get(k) for k in('symbol','regularMarketTime','previousClose','gmtoffset')},len(ts),ts[:2],ts[-2:],(q.get('close') or [])[:2],(q.get('close') or [])[-2:],list(q)
tryit('yahoo tw WTX&',yh)
def cn(sym):
    n=int(time.time()); u=f'https://ws.api.cnyes.com/ws/api/v1/charting/history?resolution=1&symbol={sym}&from={n}&to={n-86400*2}'; j=json.loads(get(u)[1]); d=j.get('data') or {}; t=d.get('t') or []; return j.get('statusCode'),len(t),t[:2],t[-2:],(d.get('c') or [])[:2],(d.get('o') or [])[-1:],list(d)
for s in('TWF:TXF:FUTURES','TWF:TXF1:FUTURES','TWF:TX:FUTURES'): tryit('cnyes '+s,lambda s=s:cn(s))
def cnq(): return get('https://ws.api.cnyes.com/ws/api/v1/quote/quotes/TWF:TXF:FUTURES?column=G,QUOTES')[1][:400]
tryit('cnyes quote',cnq)
