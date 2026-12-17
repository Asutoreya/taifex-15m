"""用線上程式 signals.simulate／swing.step 直接重跑全部歷史，和我的引擎逐筆比對。"""
import base, data
from base import *
signals.LIVE_START='2018-08-09'
tx=[{'d':d,'o':O[i],'h':H[i],'l':L[i],'c':C[i]} for i,d in enumerate(D) if d<='2026-12-15']
tx=signals.add_ma(swing.add_atr(tx)); Dt=[b['d'] for b in tx]; txi={b['d']:b for b in tx}
it=[(d,'enter','外資期貨',d) for d,z in ZT.items() if z>=1.5]
above=lambda d:d in txi and txi[d]['ma'] and txi[d]['c']>txi[d]['ma']
it+=[(d,'enter','選擇權',d) for d,z in ZO.items() if z>=1.5 and -1.5<ZT.get(d,0)<1.5 and above(d)]
sizes={}; kept=[]
for x in it:
    f=filt(x[0])
    if f['skip']: continue
    if f['half']: sizes[x[0]]=.5
    kept.append(x)
it=kept+[(d,'exit','外資 ≤ −1.5',d) for d,z in ZT.items() if z<=-1.5]
pos,tr,pend=signals.simulate(tx,signals.map_events(Dt,it,'after'),+1,start='2018-08-09',sizes=sizes,topup=True)
o,t,p=run(); mine=[x for x in t if x[2]!='放空']
print(len(tr),len(mine)); bad=0
for a,b in zip(tr,mine):
    ok=a['entryDate']==b[0] and a['exitDate']==b[1] and abs(a['R']-b[4])<.02 and a['size']==b[3] and (a['top'] is not None)==(b[5] is not None)
    if not ok: bad+=1; print(a['entryDate'],a['exitDate'],a['R'],a['size'],a['top'],b)
print('不同的筆數',bad, '平均 wR',np.mean([a['wR'] for a in tr]))
# swing.py 的狀態機
st={'lastBar':'2018-08-08','pos':None,'pending':None,'trades':[]}
bars=[dict(b,ma60=b['ma']) for b in tx]
ev=swing.step(st,bars,ZT,ZO,filt); cl=[e for e in ev if e['type']=='closed']
print('swing.py 筆數',len(cl)); k=0
for a,b in zip(cl,mine):
    if (a['entryDate'],a['exitDate'])!=(b[0],b[1]): k+=1; print(a['entryDate'],a['exitDate'],b[:2])
print('swing 不同',k)
