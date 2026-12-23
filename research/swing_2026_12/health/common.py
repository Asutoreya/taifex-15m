"""共用：規則回測（live_backtest）、2015～2018 舊外資資料、每天的部位狀態、錯開日期的假訊號、81 組鄰近參數。
舊外資資料：GitHub Joshua6300018/Taifex_Crawler 的 TXF_Foreign.csv、MXF_Foreign.csv，放 health/_cache/oldf/（或設 OLDF）。"""
import sys, os, itertools
HERE=os.path.dirname(os.path.abspath(__file__)); CACHE=os.path.join(HERE,'_cache'); OLDF=os.path.abspath(os.environ.get('OLDF',os.path.join(CACHE,'oldf'))); SEED=os.path.abspath(os.environ.get('SEED',os.path.join(CACHE,'seed')))
sys.path.insert(0,os.path.join(HERE,'..'))
from live_backtest import *
import foreign, health as HL
from multiprocessing import Pool
S0,S1,O0,O1='2018-08-09','2026-12-23','2015-06-15','2018-08-08'
def old_rows():
    out={r['date']:{'date':r['date'],'net':float(r['net'])} for r in csv.DictReader(open(R+'data/foreign.csv'))}
    def rd(f):
        o={}
        for ln in open(os.path.join(OLDF,f)):
            a=ln.strip().split(',')
            if len(a)>=2 and a[0][:2]=='20': y,m,d=a[0].split('/'); o[f'{int(y):04d}-{int(m):02d}-{int(d):02d}']=float(a[1])
        return o
    t,m=rd('TXF_Foreign.csv'),rd('MXF_Foreign.csv')
    for d in set(t)&set(m): out.setdefault(d,{'date':d,'net':t[d]+m[d]/4})
    return out
OLD=old_rows(); ZTL=zfull(OLD); DAYL=foreign.day_changes(OLD); ORR=opt_foreign.load(R+'data/opt_foreign.csv')
def bt(seg,z=None,o=None,f=None,**ak):
    """回測一段，回傳 (rules 的結果, 台指日K, 起始日)。seg：new＝2018/8～2026/12、old＝2015/6～2018/8（只有外資期貨）。"""
    kw={} if f is None else {'f':f}
    if seg=='new': R_,tx,_=rules(start=S0,end=S1,ZT=ZT if z is None else z,ZO=ZO if o is None else o,**kw); return R_,tx,S0
    R_,tx,_=rules(start=O0,end=O1,ZT=ZTL if z is None else z,ZO={},D1=DAYL,**kw); return R_,tx,O0
def acc(seg,z=None,o=None,f=None):          # 理想部位（資金放很大，不受整數口影響）
    R_,tx,st0=bt(seg,z,o,f); return account(R_,tx,cap=4e9,mult=10.,start=st0)
def daily(A): v=np.array([1.]+[x[1] for x in A]); return v[1:]/v[:-1]-1
def state(seg):
    """每天收盤時手上有什麼：long／post（外資轉空後放空）／short／0050／flat，和 0050 權重。"""
    R_,tx,st0=bt(seg); op=lambda t:[dict(t,exitDate='9999')] if t else []
    L_=R_['txL'][1]+op(R_['txL'][0]); P_=[dict(r,exitDate=r['exitDate'] or '9999') for r in R_['runs']]; H_=R_['txS'][1]+op(R_['txS'][0])
    S.LIVE_START=st0; path=dict(S.sleeve_path(ES,R_['longs']+[(R_['txS'][0],R_['txS'][1])],tx)); out={}
    for b in tx:
        d=b['d']
        if d<st0: continue
        on=lambda T:any(t['entryDate']<=d<t['exitDate'] for t in T); out[d]=('long' if on(L_) else 'post' if on(P_) else 'short' if on(H_) else '0050' if path.get(d,0)>0 else 'flat',path.get(d,0.))
    return out
def zc(rows,look=5,win=60):
    ds=sorted(rows); nv=np.array([rows[d]['net'] for d in ds]); Z={}; ch=np.full(len(ds),np.nan); ch[look:]=nv[look:]-nv[:-look]
    for i in range(look+40,len(ds)):
        w=ch[max(look,i-win):i]; w=w[~np.isnan(w)]; sd=w.std()
        if sd: Z[ds[i]]=round(ch[i]/sd,2)
    return Z
NB=list(itertools.product((4,5,6),(40,60,90),(1.25,1.5,1.75),(-1.25,-1.5,-1.75))); _c={}       # z 天數、視窗、進場、出場
def zz(p):
    l,w,a,b=p; sc=lambda z:{d:(v*1.5/a if v>0 else v*1.5/-b) for d,v in z.items()}
    if (l,w) not in _c: _c[(l,w)]=(zc(OLD,l,w),zc(ORR,l,w))
    return sc(_c[(l,w)][0]),sc(_c[(l,w)][1])
def shiftz(Z,ds,k):
    v=[Z.get(d) for d in ds]; n=len(ds); return {ds[i]:v[(i-k)%n] for i in range(n) if v[(i-k)%n] is not None}
sh=lambda r:float(np.mean(r)/np.std(r,ddof=1)*252**.5)
def mdd(r): v=np.cumprod(1+np.asarray(r)); return float((v/np.maximum.accumulate(np.r_[1.,v])[1:]-1).min()*100)
