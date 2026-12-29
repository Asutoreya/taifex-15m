"""費半兩倍做多（美國帳戶）：進出場改用總和，看每筆 R（規則本體 signals.simulate）。"""
from f1 import *
from zs import Seg
SX=LB.SX; Ds=[b['d'] for b in SX]; S.LIVE_START=S.RULE_START='2018-08-09'
def go(f):
    ut=[(S.release(d),'enter','散戶',d) for d,v in ZU.items() if v<=-1.5 and S.release(d)>='2018-08-09']
    it=[(d,'enter','x',d) for d,v in f.items() if v>=1.5 and d>='2018-08-09']+[(d,'exit','x',d) for d,v in f.items() if v<=-1.5 and d>='2018-08-09']+ut
    p,t,_=S.simulate(SX,S.map_events(Ds,it,'after'),+1); R=np.array([x['R'] for x in t]); P=np.array([x['pct'] for x in t]); return len(R),R.mean(),(R>0).mean(),R.sum(),R.mean()/R.std()*len(R)**.5,P.sum()
g=lambda o:f'{o[0]}筆 平均{o[1]:+.2f}R 勝率{o[2]:.0%} 合計{o[3]:+.0f}R t={o[4]:.1f} 漲跌合計{o[5]:+.0f}%'
print('現行',g(go(ZT)))
for a in((3,3),(4,3),(5,5),(8,6),(3,3,3,3),(5,5,5,5),(10,8,10,8),(20,8,20,8)): print(a,g(go(sumz(*a,opt=False)[0])))
