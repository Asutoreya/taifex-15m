"""加大單槓桿上限（3.75 → 3.25／3.0）與放空 ×1.0／×1.25：主參數、81 組、實際最高槓桿、−12.7% 跳空時帳戶損失。"""
import sys, itertools, os, inspect, numpy as np; sys.path.insert(0,'/home/claude/work/st')
from live_backtest import *
import live_backtest as LB
_c=os.getcwd(); os.chdir('/home/claude/work/st'); from zvar import zc; os.chdir(_c)
import foreign, opt_foreign
print('=====')
M=10*36915/10700
fr=foreign.load(R+'data/foreign.csv'); orr=opt_foreign.load(R+'data/opt_foreign.csv')
SRC=inspect.getsource(LB.account); a="    def buy(Lt,px):\n"; assert a in SRC
exec(SRC.replace(a,a+"        Lt=min(Lt,LCAP)\n",1),LB.__dict__)
def summ(v):
    e=np.array([x[1] for x in v]); yrs=len(e)/252; dd=(e/np.maximum.accumulate(e)-1).min(); r=np.diff(np.log(e))
    return dict(cagr=(e[-1]**(1/yrs)-1)*100,dd=dd*100,sh=r.mean()/r.std()*np.sqrt(252))
NB=[]
for l,w,a,b in itertools.product((4,5,6),(40,60,90),(1.25,1.5,1.75),(-1.25,-1.5,-1.75)):
    sc=lambda z:{d:(v*1.5/a if v>0 else v*1.5/-b) for d,v in z.items()}
    NB.append(rules(end=END,ZT=sc(zc(fr,l,w)),ZO=sc(zc(orr,l,w)))[:2])
Q,t2,_=rules(end=END); T={b['d']:b for b in t2}
for cap in (9.,3.25,3.0,2.5):
    for pk in (1.25,1.0):
        LB.LCAP=cap; v=LB.account(Q,t2,mult=M,post_k=pk); s=summ(v)
        lv=max((x[2]*M*T[x[0]]['c']+2*x[3])/(x[1]*4e5) for x in v)
        o=[summ(LB.account(q,t,mult=M,post_k=pk)) for q,t in NB]; P=lambda k,p:np.percentile([x[k] for x in o],p)
        print(f"加大上限 {'不限（3.75）' if cap>5 else cap}、放空 ×{pk}：主參數 年化 {s['cagr']:.1f}% Sh {s['sh']:.2f} 回檔 {s['dd']:.1f}%｜實際最高總槓桿 {lv:.2f} 倍（−12.7% 跳空 ≈ {-lv*12.7:.0f}%）｜81 組 年化中位 {P('cagr',50):.1f}% Sh 中位 {P('sh',50):.2f} 回檔中位 {P('dd',50):.1f}% 最差 5% {P('dd',5):.1f}%")
LB.LCAP=9.
