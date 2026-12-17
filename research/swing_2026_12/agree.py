"""swing.py（推播）和 signals.py（頁面）用全部歷史逐筆核對：進出場、停損、補倉、補口數、R。"""
from live_backtest import *
R_,tx,sx=rules(end='2026-12-17')
T1=R_['txL'][1]
st_={"lastBar":[b['d'] for b in tx if b['d']<'2018-08-09'][-1],"pos":None,"pending":None,"trades":[]}
bars=[dict(b,ma60=b['ma']) for b in tx]; all_=[]
cp=swing.close_pos
def keep(state,d,px,why):
    e=cp(state,d,px,why); all_.append(e); return e
swing.close_pos=keep
swing.step(st_,bars,ZT,ZO,filt)
bad=0
for a,b in zip(T1,all_):
    k=lambda x:[(q['date'],q['kind']) for q in x['adds']]
    if (a['entryDate'],a['exitDate'],k(a))!=(b['entryDate'],b['exitDate'],k(b)) or abs(a['wR']-b['wR'])>.02 or abs(a['exit']-b['exit'])>1.01: bad+=1; print('不同',a,b)
print('signals',len(T1),'swing',len(all_),'不一致',bad, '最後空手', R_['txL'][0] and R_['txL'][0]['entryDate'], st_['pos'] and st_['pos']['entryDate'])
p=R_['txL'][0]; q=st_['pos']
if p and q: print({k:(p.get(k),q.get(k)) for k in('entry','stop','n','eq','lev','size')})
