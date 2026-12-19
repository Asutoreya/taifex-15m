import os, sys
"""三項改善合併後的數字，以及放空 2 天加大口數（主參數、8 萬、81 組）。"""
import sys, itertools, os, inspect; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'))
from live_backtest import *
import live_backtest as LB
_c=os.getcwd(); os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..')); from zvar import zc; os.chdir(_c)
import foreign, opt_foreign
print('=====')
M=10*36915/10700
fr=foreign.load(R+'data/foreign.csv'); orr=opt_foreign.load(R+'data/opt_foreign.csv')
c=np.array([b['c'] for b in TX]); m=np.r_[np.full(199,np.nan),np.convolve(c,np.ones(200)/200,'valid')]; T2={b['d']:(b['c'],m[i]) for i,b in enumerate(TX)}
def f200(d):
    x=dict(filt(d)); cc,mm=T2.get(d,(None,np.nan))
    if not x['skip'] and cc is not None and not np.isnan(mm) and cc<mm:
        x['size']=min(x['size'],.5); x['half']=x['size']<1; x['boost']=False
    return x
SRC=inspect.getsource(LB.account); p1="if kind=='post': sq=np.floor(eq*swing.lev_cap(o,at)/(o*mult)+1e-9)"; assert p1 in SRC
def setk(k): exec(SRC.replace(p1,f"if kind=='post': sq=np.floor(eq*swing.lev_cap(o,at)*{k}/(o*mult)+1e-9)",1),LB.__dict__)
def per(v,a,b):
    w=[x for x in v if a<=x[0]<=b]; b0=[x for x in v if x[0]<a]; b0=b0[-1][1] if b0 else 1.
    e=np.array([x[1]/b0 for x in w]); yrs=len(e)/252; return (e[-1]**(1/yrs)-1)*100,(e/np.maximum.accumulate(np.r_[1.,e])[1:]-1).min()*100
# 81 組的規則結果先算好（放空口數只影響算帳）
NB=[]
for l,w,a,b in itertools.product((4,5,6),(40,60,90),(1.25,1.5,1.75),(-1.25,-1.5,-1.75)):
    sc=lambda z:{d:(v*1.5/a if v>0 else v*1.5/-b) for d,v in z.items()}
    NB.append(rules(end=END,f=f200,ZT=sc(zc(fr,l,w)),ZO=sc(zc(orr,l,w)))[:2])
Q,t2,_=rules(end=END,f=f200)
# 每組放空 2 天的平均報酬
pm=[]
for q,_ in NB:
    rr=[(p['entry']-p['exit'])/p['entry']*100 for p in q['runs'] if p['exitDate']]; pm.append((np.mean(rr),np.mean(np.array(rr)>0),len(rr)))
pm=np.array(pm); print('81 組的放空 2 天：每次平均報酬中位 %+.2f%%（最差組 %+.2f%%），勝率中位 %.0f%%，平均為正的組 %d/81'%(np.median(pm[:,0]),pm[:,0].min(),np.median(pm[:,1])*100,np.sum(pm[:,0]>0)))
for k in (0.,1.,1.25,1.5,2.):
    setk(k); v=LB.account(Q,t2,mult=M,short=k>0); s=st(v); s8=st(LB.account(Q,t2,mult=M,cap=8e4,short=k>0))
    out=[st(LB.account(q,t,mult=M,short=k>0)) for q,t in NB]; qq=lambda key,p:np.percentile([x[key] for x in out],p)
    a22=per(v,'2022-01-01','2022-10-31')
    print(f"放空口數 ×{k}：40 萬 {s['fin']:6.0f} 萬 年化 {s['cagr']:5.1f}% 回檔 {s['dd']:5.1f}% Sh {s['sh']:.2f}｜8 萬 年化 {s8['cagr']:.1f}% 回檔 {s8['dd']:.1f}%｜81 組 年化中位 {qq('cagr',50):.1f}% Sh 中位 {qq('sh',50):.2f} 回檔中位 {qq('dd',50):.1f}% 最差 5% {qq('dd',5):.1f}%")
setk(1.)
# 夜盤也停損（現在頁面的說明）做比較：用 t2 的寫法
