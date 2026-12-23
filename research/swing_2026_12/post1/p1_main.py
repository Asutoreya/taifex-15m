"""外資轉空後放空：第 1 天外資大量回補就只放 1 天（2026/12/23 上線）。只用 repo 內的資料（2018/8 起），線上規則 run_rules 直接跑。"""
import sys, os, itertools; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'))
from live_backtest import *
import live_backtest as LB
from zvar import zc
from multiprocessing import Pool
M=10*36915/10700; fr=foreign.load(R+'data/foreign.csv'); orr=opt_foreign.load(R+'data/opt_foreign.csv')
NB=list(itertools.product((4,5,6),(40,60,90),(1.25,1.5,1.75),(-1.25,-1.5,-1.75)))
def zz(p):
    l,w,a,b=p; sc=lambda z:{d:(v*1.5/a if v>0 else v*1.5/-b) for d,v in z.items()}; return sc(zc(fr,l,w)),sc(zc(orr,l,w))
def job(a):
    p,k=a; S.POST_CUT_K=k if k is not None else .5; z=zz(p) if p else (ZT,ZO)
    Q,t2,_=rules(ZT=z[0],ZO=z[1],D1=DAY1 if k is not None else None); v=account(Q,t2,mult=M); s=st(v); return a,(s['cagr'],s['sh'],s['dd'],s['fin'],sum(r['why']==S.WHY1 for r in Q['runs']))
if __name__=='__main__':
    R0,tx,_=rules(D1=None); ix={b['d']:i for i,b in enumerate(tx)}; g={}
    for r in R0['runs']:
        i=ix[r['entryDate']]; k=(DAY1.get(r['entryDate']) or {}).get('k')
        if k is None or i+2>=len(tx) or r['why']!=S.WHY2: continue
        g.setdefault('回補 >0.5 倍' if k>.5 else '其他',[]).append((tx[i+1]['o']-tx[i+2]['o'])/tx[i+1]['o']*100)
    for a,b in g.items(): print(f'第 2 天放空報酬（抱滿 2 天的單）{a}：{len(b)} 次，平均 {np.mean(b):+.2f}%，勝率 {np.mean(np.array(b)>0)*100:.0f}%')
    KS=(None,0.,.25,.4,.5,.6,.75,1.)
    with Pool(2) as P: r=dict(P.imap_unordered(job,[(p,k) for p in [None]+NB for k in (KS if p is None else (None,.5))]))
    for k in KS: x=r[(None,k)]; print(f"門檻 {'一律 2 天' if k is None else k}：改 1 天 {x[4]:2d} 次 {x[3]:.0f} 萬 年化 {x[0]:.1f}% Sharpe {x[1]:.2f} 回檔 {x[2]:.1f}%")
    A,B=(np.array([r[(p,k)][:3] for p in NB]) for k in (None,.5)); print(f'81 組：Sharpe 變好 {np.mean(B[:,1]>A[:,1])*100:.0f}%，年化中位 {np.median(A[:,0]):.1f}→{np.median(B[:,0]):.1f}%，最差 5% 回檔 {np.percentile(A[:,2],5):.1f}→{np.percentile(B[:,2],5):.1f}%')
