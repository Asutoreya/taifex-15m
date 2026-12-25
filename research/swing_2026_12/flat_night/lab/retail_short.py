"""現有『台指做空』（美國散戶大買＋台指在季線下）的樣本外：用 1999/6 起小那散戶部位跑 2000～2011，和現在用的 2011 後比。照線上規則的停損、出場（沒有外資 z 時只看散戶 z 與停損）。"""
import sys; sys.path.insert(0,'/home/claude/work/repo/research/swing_2026_12/regime')
from base import *
sys.path.insert(0,'/home/claude/work/lab')
from cotlib import cot,zk,rel
import pandas as pd
d=cot('209742'); n=d.l-d.s; z=zk(n); Z={str(a.date()):float(v) for a,v in z.items()}
t=cot('209742',rep='tff_fut'); zt=zk(t.l-t.s); 
def runS(ZU,start,end,ZTx):
    S.LIVE_START=start; tx=[b for b in TXS if b['d']<=end]; return S.run_rules(tx,[],ZTx,{},ZU,lambda d:{'skip':False,'half':False,'size':1.,'text':''},{})['txS']
def rep(nm,ts):
    x=np.array([q['pct'] for q in ts]); R_=np.array([q['R'] for q in ts]); print(nm,'筆',len(x),'勝率%.0f%% 平均%+.2f%% %+.2fR 合計%+.1fR'%((x>0).mean()*100,x.mean(),R_.mean(),R_.sum()) if len(x) else ''); 
    for q in ts: print('   ',q['entryDate'],q['exitDate'],q['pct'],q['R'],q['why'][:12])
ZT0={}      # 2011 以前沒有外資期貨 z：只用散戶 z 出場
a=runS(Z,'2000-07-01','2011-05-31',ZT0); rep('2000/7～2011/5（沒看過）',a[1])
b=runS(ZU,'2011-06-01','2018-08-08',ZTL); rep('2011/6～2018/8',b[1])
c=runS(ZU,'2018-08-09','2026-12-24',ZT); print('2018/8 後（不管有沒有多單）'); rep('',c[1])
