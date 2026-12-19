"""VIX 加大只在台指收盤站上季線（60 日線）時才用；不在季線上就照原本（費半弱減半）。"""
import sys, itertools, os; sys.path.insert(0,'/home/claude/work/st')
from live_backtest import *
_c=os.getcwd(); os.chdir('/home/claude/work/st'); from zvar import zc; os.chdir(_c)
import foreign, opt_foreign, usmkt, live_backtest as LB, signals as SG
print('=====')
M=10*36915/10700
fr=foreign.load(R+'data/foreign.csv'); orr=opt_foreign.load(R+'data/opt_foreign.csv')
closes={b['d']:b['c'] for b in TX}; D=sorted(closes); C=np.array([closes[d] for d in D]); ix={d:i for i,d in enumerate(D)}
def ma(k):
    cs=np.cumsum(np.r_[0,C]); m=np.r_[np.full(k-1,np.nan),(cs[k:]-cs[:-k])/k]; return {d:m[i] for d,i in ix.items()}
MA={k:ma(k) for k in (20,40,60,120,200)}
base=LB.filt
def mk(k):
    def f(d):
        x=base(d)
        if k and x.get('boost') and not (d in closes and closes[d]>MA[k][d]):
            x=dict(x,boost=False); x['size']=0.5 if (x['soxGap'] is not None and x['soxGap']<usmkt.SOX_HALF) else 1.0; x['half']=x['size']<1
        return x
    return f
def nb(f):
    out=[]
    for l,w,a,b in itertools.product((4,5,6),(40,60,90),(1.25,1.5,1.75),(-1.25,-1.5,-1.75)):
        sc=lambda z:{d:(v*1.5/a if v>0 else v*1.5/-b) for d,v in z.items()}
        Q,t2,_=rules(end='2026-12-17',f=f,ZT=sc(zc(fr,l,w)),ZO=sc(zc(orr,l,w))); out.append(st(account(Q,t2,mult=M)))
    return out
def per(v,a,b):
    w=[x for x in v if a<=x[0]<=b]; b0=[x for x in v if x[0]<a]; b0=b0[-1][1] if b0 else 1.
    return st([(x[0],x[1]/b0) for x in w])
for lab,k in [('現在（不看季線）',None),('站上季線才加大',60),('站上 20 日線',20),('站上 40 日線',40),('站上 120 日線',120),('站上 200 日線',200)]:
    f=mk(k); R_,tx,_=rules(end='2026-12-17',f=f); v=account(R_,tx,mult=M); s=st(v); s8=st(account(R_,tx,mult=M,cap=8e4))
    a=per(v,'2018-01-01','2021-12-31'); b=per(v,'2022-01-01','2026-12-31')
    bt=[(t['entryDate'][2:],t['pct']) for t in R_['txL'][1] if t['size']>1]
    n=nb(f); dd=np.array([x['dd'] for x in n]); q=lambda key,p:np.percentile([x[key] for x in n],p)
    print(f"{lab:14s}｜40萬 {s['fin']:6.0f}萬 年化 {s['cagr']:5.1f}% Sh {s['sh']:.2f} 回檔 {s['dd']:5.1f}%｜8萬 {s8['fin']/5:5.0f}萬｜前段 {a['cagr']:.1f}%/{a['dd']:.1f}% 後段 {b['cagr']:.1f}%/{b['dd']:.1f}%")
    print(f"   81 組：年化中位 {q('cagr',50):5.1f}% Sharpe 中位 {q('sh',50):.2f}｜回檔 中位 {q('dd',50):5.1f}% 25% {q('dd',25):5.1f}% 最差 5% {q('dd',5):5.1f}%｜超過 −40% {int((dd<=-40).sum())} 組")
    print('   加大的單',bt)
