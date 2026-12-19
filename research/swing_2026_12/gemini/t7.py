import os, sys
import sys, inspect; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'))
from live_us import *
import live_us as LU, signals as SG
print('=====')
R0,tx0,sx0=rules(end='2026-12-10')
U=us(R0,sx0,tx0,volw=True); D=[x[0] for x in U]; e=np.array([x[1] for x in U]); dd=e/np.maximum.accumulate(e)-1; k=int(np.argmin(dd)); p=int(np.argmax(e[:k+1]))
print('美國帳戶最大回檔 %s→%s，期間的 USD 單：'%(D[p],D[k]))
for t in R0['soxL'][1]:
    if D[p]<=t['exitDate'] and t['entryDate']<=D[k]: print('   ',t['entryDate'],'→',t['exitDate'],f"{t['pct']:+.1f}%",t['entryWhy'][:22],'|',t['why'][:12])
src=inspect.getsource(SG.run_rules)
a='    soxL = simulate(sox, map_events(Dsox, it, "after"), +1)'
assert a in src
src=src.replace(a,'    it = [x for x in it if x[1] != "enter" or SOXF(x[0])]\n'+a,1); exec(src,SG.__dict__)
def per(e,D,a,b):
    w=[i for i,d in enumerate(D) if a<=d<=b]; x=e[w]/e[w[0]-1] if w[0] else e[w]; return (x[-1]-1)*100
for lab,fn in (('現在',lambda d:True),('標普 20 天跌超過 5% 不進',lambda d:not filt(d)['skip']),
               ('費半在 200 日線下不進',lambda d:(filt(d)['soxGap'] is None or filt(d)['soxGap']>0)),
               ('兩個都要',lambda d:not filt(d)['skip'] and (filt(d)['soxGap'] is None or filt(d)['soxGap']>0))):
    SG.SOXF=fn; Q,t_,s_=rules(end='2026-12-10'); U=us(Q,s_,t_,volw=True); e=np.array([x[1] for x in U]); e/=e[0]; D=[x[0] for x in U]; yrs=len(e)/252
    ts=Q['soxL'][1]
    print(f"{lab:16s}：{len(ts)} 筆 勝率 {np.mean([t['pct']>0 for t in ts])*100:.0f}%｜年化 {(e[-1]**(1/yrs)-1)*100:.1f}% 最大回檔 {(e/np.maximum.accumulate(e)-1).min()*100:.1f}%｜2018–21 {per(e,D,'2018-08-09','2021-12-31'):+.0f}% 2022–26 {per(e,D,'2022-01-01','2026-12-10'):+.0f}%")
