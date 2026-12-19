import os, sys
"""改善方案用真實訊號（2018/8～2026/12）：主參數、8 萬、81 組。"""
import sys, itertools, os; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'))
from live_backtest import *
import live_backtest as LB
_c=os.getcwd(); os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..')); from zvar import zc; os.chdir(_c)
import foreign, opt_foreign
print('=====')
M=10*36915/10700
fr=foreign.load(R+'data/foreign.csv'); orr=opt_foreign.load(R+'data/opt_foreign.csv')
c=np.array([b['c'] for b in TX]); m=np.r_[np.full(199,np.nan),np.convolve(c,np.ones(200)/200,'valid')]; T2={b['d']:(b['c'],m[i]) for i,b in enumerate(TX)}
def wrap(mode,cap=None):
    def f(d):
        x=dict(filt(d)); cc,mm=T2.get(d,(None,np.nan))
        if mode and not x['skip'] and cc is not None and not np.isnan(mm) and cc<mm:
            if mode=='half': x['size']=min(x['size'],.5); x['half']=x['size']<1; x['boost']=False
            else: x['skip']=True; x['size']=0.
        if cap and x['size']>1: x['size']=cap
        return x
    return f
def per(v,a,b):
    w=[x for x in v if a<=x[0]<=b]; b0=[x for x in v if x[0]<a]; b0=b0[-1][1] if b0 else 1.
    e=np.array([x[1]/b0 for x in w]); return (e[-1]-1)*100,(e/np.maximum.accumulate(np.r_[1.,e])[1:]-1).min()*100
for lab,mode,cap in (('現在',None,None),('台指在 200 日線下：最多半倉','half',None),('台指在 200 日線下：不進場','skip',None),('VIX 加大改 ×1.25',None,1.25)):
    f=wrap(mode,cap); Q,t2,_=rules(end=END,f=f); v=account(Q,t2,mult=M); s=st(v); s8=st(account(Q,t2,mult=M,cap=8e4))
    sk=[x['date'] for x in Q['skipped']]
    out=[]
    for l,w,a,b in itertools.product((4,5,6),(40,60,90),(1.25,1.5,1.75),(-1.25,-1.5,-1.75)):
        sc=lambda z:{d:(v_*1.5/a if v_>0 else v_*1.5/-b) for d,v_ in z.items()}
        Q2,t3,_=rules(end=END,f=f,ZT=sc(zc(fr,l,w)),ZO=sc(zc(orr,l,w))); out.append(st(account(Q2,t3,mult=M)))
    q=lambda k,p:np.percentile([x[k] for x in out],p)
    r22=per(v,'2022-01-01','2022-10-31')
    print(f"{lab}｜40 萬 {s['fin']:6.0f} 萬 年化 {s['cagr']:5.1f}% 回檔 {s['dd']:5.1f}% Sh {s['sh']:.2f}｜8 萬 年化 {s8['cagr']:.1f}%｜2022 {r22[0]:+.1f}%/{r22[1]:.1f}%｜81 組：年化中位 {q('cagr',50):.1f}% Sh 中位 {q('sh',50):.2f} 回檔中位 {q('dd',50):.1f}% 最差 5% {q('dd',5):.1f}%｜不進場 {len(sk)} 次")
