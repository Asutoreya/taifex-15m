import json,re,time,urllib.request,csv,io
from datetime import datetime,timedelta,timezone
UA={"User-Agent":"Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36","Accept-Language":"zh-TW,zh;q=0.9","Accept":"*/*"}
def say(t,x): print(f"::notice title={t}::{str(x)[:1500]}")
def get(u,t=25):
    with urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=t) as q: return q.read()
TP=timezone(timedelta(hours=8)); T=lambda s:datetime.fromtimestamp(s,TP)
def tryit(n,f):
    try: say(n,f())
    except Exception as e: say(n,f"{type(e).__name__} {e} {getattr(e,'code','')}")
B={}; log=[]
def page(frm,to,extra=''):
    j=json.loads(get(f'https://ws.api.cnyes.com/ws/api/v1/charting/history?resolution=1&symbol=TWF:TXF:FUTURES&from={frm}&to={to}{extra}')); return j.get('data') or {}
n=int(time.time())
for frm,to,ex in((n,n-86400*3,''),(n,n-86400*6,''),(n-86400*1,n-86400*3,''),):
    d=page(frm,to,ex); t=d.get('t') or []; log.append((str(T(frm))[5:16],str(T(to))[5:16],len(t),str(T(t[-1]))[5:16] if t else '',str(T(t[0]))[5:16] if t else '',d.get('nextTime'),str(d.get('session'))[:300],d.get('s')))
say('分頁',log)
nx=page(n,n-86400*3).get('nextTime'); frm=n; seen=[]
for k in range(8):
    d=page(frm,frm-86400*8); t=d.get('t') or []
    for i,x in enumerate(t): B[x]=[d[c][i] for c in 'ohlcv']
    seen.append((len(t),str(T(t[-1]))[5:16] if t else '',str(T(t[0]))[5:16] if t else '',d.get('nextTime')))
    if not d.get('nextTime') or not t: break
    frm=int(d['nextTime'])
say('往前翻',seen)
off={r['time']:r for r in csv.DictReader(io.StringIO(get('https://raw.githubusercontent.com/Asutoreya/taifex-15m/main/data/tx_15m.csv').decode()))}
K={}
for x in sorted(B):
    a=T(x); o,h,l,c,v=B[x]; k=a.replace(minute=a.minute//15*15,second=0).strftime('%Y-%m-%d %H:%M'); q=K.get(k)
    if q is None: K[k]=[o,h,l,c,v,1]
    else: q[1]=max(q[1],h);q[2]=min(q[2],l);q[3]=c;q[4]+=v;q[5]+=1
com=[k for k in sorted(K) if k in off]; f=['open','high','low','close']; D=[[K[k][i]-float(off[k][f[i]]) for i in range(4)] for k in com]
say('比對',(len(K),len(com),[k for k in K if k not in off][:6],[k for k in off if min(K)<=k<=max(K) and k not in K][:6]))
say('差距',{f[i]:dict(max=max(abs(d[i]) for d in D),same=sum(d[i]==0 for d in D)) for i in range(4)} if D else '')
bad=[(k,[int(x) for x in d]) for k,d in zip(com,D) if any(abs(x)>5 for x in d)]; say('差超過5點',(len(bad),bad[:12])); say('量',[(k,round(K[k][4]),off[k]['volume'],K[k][5]) for k in com[:3]+com[-3:]])
def fm():
    j=json.loads(get('https://api.finmindtrade.com/api/v4/data?dataset=TaiwanFuturesDaily&data_id=TX&start_date=2026-12-18')); return [(x['date'],x['trading_session'],x['contract_date'],x['open'],x['max'],x['min'],x['close']) for x in j['data'] if x['contract_date']=='202701']
tryit('finmind',fm)
def oa():
    j=json.loads(get('https://openapi.taifex.com.tw/v1/DailyMarketReportFut')); return len(j),[x for x in j if x['Contract']=='TX' and x['ContractMonth(Week)']=='202701']
tryit('openapi',oa)
