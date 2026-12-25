"""模擬 12/28 起的盤中流程：線上程式的私人副本＋假時鐘＋假鉅亨網（可設延遲、缺頭、盤別切換）。不連網、不推播。"""
import sys,os,json,shutil,csv,copy,contextlib,io,urllib.error
from datetime import datetime,timedelta,date
sys.dont_write_bytecode=True
S='/tmp/claude-0/s/639170154110/scratchpad/'; R=S+'ver/repo/'
sys.path[:0]=[R,R+'tools']
for k in ('NTFY_TOPIC','SWING_LIVE','SWING_CAPITAL','SWING_SMALL','NTFY_TOKEN'): os.environ.pop(k,None)
import numpy as np
import swing,signals,gap10,night,txalt,intraday,mktdays,foreign,opt_foreign
TPE=txalt.TPE
D=datetime.fromisoformat
class Clock:
    def __init__(s,t): s.t=D(t)
    def __call__(s): return s.t
    def sleep(s,x): s.t+=timedelta(seconds=x)
sent=[]
CLK=[None]
def _send(t,m,p=3):
    now=CLK[0]().replace(tzinfo=TPE); t,m=mktdays.fix_when(t,now),mktdays.fix_when(m,now)
    sent.append((CLK[0]().strftime('%m-%d %H:%M:%S'),t,m,p)); return True,'ok'
swing.send=_send
def blocked(*a,**k): raise urllib.error.HTTPError('u',403,'Forbidden',{},None)
intraday.near_symbol=intraday.post=blocked; intraday.get_session=blocked
ep=lambda t:int(t.replace(tzinfo=TPE).timestamp())
class Feed:
    """truth：[(開始時間 datetime, o,h,l,c,v)]，按時間排好。delay：秒；head：開盤後前幾分鐘缺；sess(now)→[(start,end)…]。"""
    def __init__(s,truth,delay=0,head=0,sess=None,slow=0.3,fail=None): s.tr,s.delay,s.head,s.sess,s.slow,s.fail=truth,delay,head,sess,slow,fail
    def __call__(s,url):
        CLK[0].sleep(s.slow); now=CLK[0]()
        if s.fail and s.fail(now): raise OSError('連不上')
        ss=s.sess(now); lim=now-timedelta(seconds=s.delay); t=[];q={k:[] for k in 'ohlcv'}
        for b in s.tr:
            if b[0]>lim: break
            a=next((x for x in ss if x[0]<=b[0]<x[1]),None)
            if a is None: continue
            if s.head and b[0]<a[0]+timedelta(minutes=s.head): continue
            o,h,l,c,v=b[1:]
            if b[0]+timedelta(minutes=1)>lim: c=o+(c-o)*((lim-b[0]).total_seconds()/60); h=max(o,c); l=min(o,c)      # 還沒走完的那一分鐘
            t.append(ep(b[0])); [q[k].append(x) for k,x in zip('ohlcv',(o,h,l,c,v))]
        return {'data':{'t':t[::-1],**{k:v[::-1] for k,v in q.items()},'session':[[ep(a),ep(b)] for a,b in ss]}}
def setfeed(f):
    g=lambda url:f(url); txalt.cnyes.__defaults__=(g,); txalt.live.__defaults__=(g,); txalt.night_15m.__defaults__=(g,)
def world(name):
    W=S+'ver/tmp/'+name+'/'; shutil.rmtree(W,ignore_errors=True); shutil.copytree(R+'data',W); return W
def linpath(t0,pts,n):
    """分段直線的 1 分K：pts＝[(第幾分鐘, 價格)…]"""
    x=np.interp(np.arange(n+1),[p[0] for p in pts],[p[1] for p in pts]); out=[]
    for i in range(n): o,c=round(x[i]),round(x[i+1]); out.append((t0+timedelta(minutes=i),o,max(o,c)+3,min(o,c)-3,c,10))
    return out
def quiet(f,*a,**k):
    b=io.StringIO()
    with contextlib.redirect_stdout(b): r=f(*a,**k)
    return r,b.getvalue()
