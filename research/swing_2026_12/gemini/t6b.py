import os, sys
import sys, inspect, pickle, csv; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'))
from live_us import *
import live_us as LU, live_backtest as LB
print('=====')
M=10*36915/10700
# 美國帳戶：USD 用風險上限買
R0,tx0,sx0=rules(end='2026-12-10')
src=inspect.getsource(LU.us)
rep=[("if hold: eq*=(u[0]/up[1]) if u and up else 1+2*(b['o']/p['c']-1)","if hold: eq*=1+cw*(((u[0]/up[1]) if u and up else 1+2*(b['o']/p['c']-1))-1)"),
     ("if d in ent: cur=ent[d]; hold=True; eq*=1-cost","if d in ent: cur=ent[d]; hold=True; cw=min(1.,RK/(2*2*SA[d]/cur['entry'])); eq*=1-cost*cw"),
     ("eq*=1+2*(cur['exit']/b['o']-1); eq*=1-cost","eq*=1+cw*2*(cur['exit']/b['o']-1); eq*=1-cost*cw"),
     ("elif hold: eq*=(u[1]/u[0]) if u else 1+2*(b['c']/b['o']-1)","elif hold: eq*=1+cw*(((u[1]/u[0]) if u else 1+2*(b['c']/b['o']-1))-1)")]
for a,b in rep:
    assert a in src,a; src=src.replace(a,b)
src=src.replace("held=0.","held=0.; cw=1.",1)
exec(src,LU.__dict__); LU.SA={sx0[i]['d']:sx0[i-1]['atr'] for i in range(1,len(sx0))}
for rk in (99.,.20,.15,.10):
    LU.RK=rk; U=LU.us(R0,sx0,tx0,volw=True); e=np.array([x[1] for x in U]); e/=e[0]; yrs=len(e)/252
    print(f'美國帳戶 USD 風險上限 {"不設" if rk>9 else f"{rk*100:.0f}%"}：年化 {(e[-1]**(1/yrs)-1)*100:.1f}% 最大回檔 {(e/np.maximum.accumulate(e)-1).min()*100:.1f}%')
ws=[min(1.,.15/(4*LU.SA[t['entryDate']]/t['entry'])) for t in R0['soxL'][1]]; print('  15%% 上限時 USD 比例：中位 %.0f%%，最低 %.0f%%'%(np.median(ws)*100,min(ws)*100))
# 停手機制的成本／效益（R 單位，81 組）
nb=pickle.load(open('/tmp/nb81.pkl','rb'))
def apply(ts):
    c=pk=0.; k=0; tot=0.; st_='ok'
    for t in ts:
        w={'ok':1.,'half':.5,'pause':0.}[st_]; tot+=t['wR']*w
        c+=t['wR']; pk=max(pk,c); k=k+1 if t['R']<0 else 0
        st_='pause' if pk-c>4 else 'half' if (pk-c>3 or k>5) else 'ok'
    return tot,c
r=np.array([apply(ts) for _,ts in nb.values()])
print('停手機制：81 組平均總 R 有機制 %.1f vs 沒有 %.1f；有改變的 %d 組裡，機制讓總 R 變多的 %d 組'%(r[:,0].mean(),r[:,1].mean(),np.sum(np.abs(r[:,0]-r[:,1])>1e-9),np.sum(r[:,0]>r[:,1]+1e-9)))
def apply2(ts):   # 用不加權的 R（加大／半倉都當 1 筆）判斷
    c=pk=0.; k=0; tot=0.; st_='ok'
    for t in ts:
        w={'ok':1.,'half':.5,'pause':0.}[st_]; tot+=t['wR']*w
        c+=t['R']; pk=max(pk,c); k=k+1 if t['R']<0 else 0
        st_='pause' if pk-c>4 else 'half' if (pk-c>3 or k>5) else 'ok'
    return tot
print('  改用不加權 R 判斷：平均總 R %.1f'%np.mean([apply2(ts) for _,ts in nb.values()]))
