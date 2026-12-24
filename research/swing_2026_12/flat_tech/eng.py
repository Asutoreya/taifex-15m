"""回測引擎：1 分K 逐分鐘走，停損停利用盤中高低點；同一分鐘兩邊都碰到算停損；停利要穿過才算成交；跳空穿過停損用開盤價。"""
import numpy as np, json, os
from numba import njit
W=os.environ.get('TECHW',os.path.join(os.path.dirname(os.path.abspath(__file__)),'_cache'))+'/'
z=np.load(W+'tx1m.npz',allow_pickle=False)
DAY,SES,KEY=z['day'].astype(np.int64),z['ses'].astype(np.int64),z['key'].astype(np.int64); O,H,L,C,V,RAW=z['o'],z['h'],z['l'],z['c'],z['v'],z['raw']
DATES=[str(x) for x in z['dates']]; ND=len(DATES); N=len(O); SETT=set(z['sett'].tolist())
def _first(ses):
    a=np.full(ND,-1); b=np.full(ND,-1); m=np.flatnonzero(SES==ses); d=DAY[m]; u,f=np.unique(d,return_index=True); a[u]=m[f]; b[u]=m[np.r_[f[1:]-1,len(m)-1]]; return a,b
N0,N1=_first(0); D0,D1=_first(1)                 # 每個交易日：夜盤第一／最後一分鐘、日盤第一／最後一分鐘 的索引（-1＝沒有）
def at(day,ses,key):
    """(交易日, 盤別) 裡，分鐘結束 ≥ key 的第一個索引；沒有＝-1。key 可以是陣列或純量。"""
    a,b=(N0,N1) if ses==0 else (D0,D1); day=np.atleast_1d(day); key=np.broadcast_to(key,day.shape); out=np.full(len(day),-1)
    for i,(d,k) in enumerate(zip(day,key)):
        if a[d]<0: continue
        j=a[d]+np.searchsorted(KEY[a[d]:b[d]+1],k)
        if j<=b[d]: out[i]=j
    return out
_ST=json.load(open(W+'state.json')) if os.path.exists(W+'state.json') else {}
STATE=[_ST.get(d,[None,0])[0] for d in DATES]
FLAT=np.array([s in('flat','0050') for s in STATE]); KNOWN=np.array([s is not None for s in STATE])
INTR=np.isin(DATES,[x[0] for x in json.load(open(W+'intraday_exit.json'))]) if os.path.exists(W+'intraday_exit.json') else np.zeros(ND,bool)   # 規則盤中才停損出場的日子：那天日盤不算空手
def flat_at(i):
    """第 i 分鐘時規則手上有沒有台指部位：日盤看當天，夜盤看前一個交易日。"""
    d=DAY[i]; q=np.where(SES[i]==1,d,np.maximum(d-1,0)); return FLAT[q]&~((SES[i]==1)&INTR[d]),KNOWN[q]
@njit(cache=True)
def sim(i0,side,sl,tp,dl,o,h,l,c,trail,be,tick,overlap):
    """i0：進場那一分鐘（用開盤價進）；sl/tp：價格距離（tp<=0 沒有停利）；dl：最晚在哪一分鐘收盤出場；
    trail>0：移動停損距離（倍數×sl，從最有利的價位算）；be>0：獲利到 be×sl 後停損移到成本。回傳 n×7：進場索引、出場索引、方向、進價、出價、原因、最大不利(%)。"""
    n=len(i0); R=np.empty((n,8)); m=0; busy=-1
    for k in range(n):
        i=i0[k]
        if i<0 or dl[k]<i: continue
        if not overlap and i<=busy: continue
        s=side[k]; e=o[i]; st=e-s*sl[k]; tg=e+s*tp[k] if tp[k]>0 else (1e18 if s>0 else -1e18); best=e; worst=e; out=c[dl[k]]; why=0; j=i
        while True:
            if j>i:
                if s*(o[j]-st)<=0: out=o[j]; why=1; break
                if s*(o[j]-tg)>0: out=o[j]; why=2; break
            lo=l[j] if s>0 else h[j]; hi=h[j] if s>0 else l[j]
            if s*(lo-worst)<0: worst=lo
            if s*(lo-st)<=0: out=st; why=1; break
            if s*(hi-tg)>=tick*e: out=tg; why=2; break
            if j>=dl[k]: out=c[j]; why=0; break
            if s*(hi-best)>0: best=hi
            if trail>0:
                t=best-s*trail*sl[k]
                if s*(t-st)>0: st=t
            if be>0 and s*(best-e)>=be*sl[k] and s*(e-st)>0: st=e
            j+=1
        R[m,0]=i; R[m,1]=j; R[m,2]=s; R[m,3]=e; R[m,4]=out; R[m,5]=why; R[m,6]=s*(worst/e-1); R[m,7]=sl[k]/e; m+=1; busy=j
    return R[:m]
TICK=0.00003
def run(i0,side,sl,tp,dl,trail=0.,be=0.,overlap=False):
    i0=np.asarray(i0,np.int64); f=lambda x:np.broadcast_to(np.asarray(x,float),i0.shape).copy(); side=np.broadcast_to(np.asarray(side,np.int64),i0.shape).copy(); dl=np.broadcast_to(np.asarray(dl,np.int64),i0.shape).copy(); o=np.argsort(i0,kind='stable')
    return sim(i0[o],side[o],f(sl)[o],f(tp)[o],dl[o],O,H,L,C,float(trail),float(be),TICK,overlap)
COST=0.00025
def ret(R,cost=COST): return R[:,2]*(R[:,4]/R[:,3]-1)-cost
YR=np.array([int(d[:4]) for d in DATES])
def stat(R,cost=COST,mask=None):
    r=ret(R,cost); 
    if mask is not None: r=r[mask]; R=R[mask]
    n=len(r)
    if n<5: return dict(n=n,win=np.nan,avg=np.nan,pf=np.nan,t=np.nan,R=np.nan,mdd=np.nan,tot=np.nan)
    w=r[r>0].sum(); q=-r[r<0].sum(); eq=np.cumsum(r); dd=(eq-np.maximum.accumulate(np.r_[0,eq])[1:]).min()
    return dict(n=n,win=100*np.mean(r>0),avg=100*r.mean(),pf=w/q if q else np.inf,t=r.mean()/r.std(ddof=1)*n**.5,R=np.mean(r/R[:,7]),mdd=100*dd,tot=100*r.sum())
class Bars:
    """把 1 分K 合成 tf 分K。ses：'day' 只用日盤、'all' 日夜盤都用、'night'。每根：o h l c v、i0 i1（第一、最後一分鐘索引）、day ses k0（起始分鐘）。"""
    def __init__(s,tf,ses='all'):
        m=np.arange(N) if ses=='all' else np.flatnonzero(SES==(1 if ses=='day' else 0)); st=np.where(SES[m]==1,525,-540); b=(KEY[m]-1-st)//tf
        g=DAY[m].astype(np.int64)*4000+SES[m]*2000+b; cut=np.flatnonzero(np.diff(g))+1; a=np.r_[0,cut]; e=np.r_[cut,len(m)]-1
        s.tf=tf; s.i0=m[a]; s.i1=m[e]; s.o=O[s.i0]; s.c=C[s.i1]; s.h=np.maximum.reduceat(H[m],a); s.l=np.minimum.reduceat(L[m],a); s.v=np.add.reduceat(V[m],a)
        s.day=DAY[s.i0]; s.ses=SES[s.i0]; s.k0=(st[a]+b[a]*tf).astype(int); s.k1=s.k0+tf; s.n=len(a)
        s.new=np.r_[True,(s.day[1:]!=s.day[:-1])|(s.ses[1:]!=s.ses[:-1])]
    def nxt(s,i): return s.i1[i]+1                # 這根收完後，下一分鐘（可進場的最早時間；可能是下一盤的第一分鐘）
def sma(x,n):
    r=np.full(len(x),np.nan); c=np.cumsum(np.r_[0,x]); r[n-1:]=(c[n:]-c[:-n])/n; return r
@njit(cache=True)
def ema(x,n):
    r=np.empty(len(x)); a=2/(n+1); p=x[0]
    for i in range(len(x)): p=p+a*(x[i]-p); r[i]=p
    return r
@njit(cache=True)
def rma(x,n):
    r=np.full(len(x),np.nan); p=np.mean(x[:n]); r[n-1]=p
    for i in range(n,len(x)): p=p+(x[i]-p)/n; r[i]=p
    return r
def tr(h,l,c): p=np.r_[c[0],c[:-1]]; return np.maximum(h-l,np.maximum(abs(h-p),abs(l-p)))
def atr(h,l,c,n=14): return sma(tr(h,l,c),n)
def rsi(c,n):
    d=np.diff(c,prepend=c[0]); u=rma(np.maximum(d,0),n); w=rma(np.maximum(-d,0),n); return 100*u/(u+w+1e-12)
def std(x,n):
    r=np.full(len(x),np.nan); c=np.cumsum(np.r_[0,x]); c2=np.cumsum(np.r_[0,x*x]); m=(c[n:]-c[:-n])/n; r[n-1:]=np.sqrt(np.maximum((c2[n:]-c2[:-n])/n-m*m,0)); return r
@njit(cache=True)
def rmax(x,n):
    r=np.full(len(x),np.nan)
    for i in range(n-1,len(x)):
        m=x[i]
        for j in range(i-n+1,i): m=max(m,x[j])
        r[i]=m
    return r
def rmin(x,n): return -rmax(-x,n)
def lag(x,k=1): r=np.full(len(x),np.nan); r[k:]=x[:-k]; return r
# 日K（日盤）和日波動
class _D: pass
Dd=_D(); ok=D0>=0
Dd.o=np.where(ok,O[np.maximum(D0,0)],np.nan); Dd.c=np.where(ok,C[np.maximum(D1,0)],np.nan)
Dd.h=np.array([H[a:b+1].max() if a>=0 else np.nan for a,b in zip(D0,D1)]); Dd.l=np.array([L[a:b+1].min() if a>=0 else np.nan for a,b in zip(D0,D1)])
Dd.v=np.array([V[a:b+1].sum() if a>=0 else np.nan for a,b in zip(D0,D1)])
Dd.atr=atr(Dd.h,Dd.l,Dd.c,14); Dd.atr20=atr(Dd.h,Dd.l,Dd.c,20)
PA=lag(Dd.atr20 if os.environ.get("ATRN")=="20" else Dd.atr)                                    # 昨天收盤時的 ATR14（價格單位）：今天盤中用這個，不偷看
PC=lag(Dd.c); PH=lag(Dd.h); PL=lag(Dd.l); PO=lag(Dd.o)
