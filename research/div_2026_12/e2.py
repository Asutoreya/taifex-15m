"""E2 補充：扣掉最近三年、訊號改用美元指數（線上用的）、成本對照、最大回檔金額、三腳同樣做法、和規則合起來晚一天。"""
from e1 import *
P=prep(); B=('2000-01-03','2026-12-24'); q=lambda n,*a,**k: print(n,m(run(*a,**k)[1]))
q('全部',P,IX,*B); q('到2023',P,IX,'2000-01-03','2023-12-31'); q('到2017',P,IX,'2000-01-03','2017-12-31'); q('2024起',P,IX,'2024-01-01','2026-12-24')
dxs=DXY.dropna(); sd=(dxs>dxs.rolling(100).mean()).reindex(IX,method='ffill').values
on=P[0].copy(); on[:,1]=sd; P3=(on,)+P[1:]; q('美元訊號改用美元指數、隔天才進出',P3,IX,*B,lag=2); q('（對照）自己的價格、隔天才進出',P,IX,*B,lag=2)
q('從不看均線、一直抱兩腳',(np.ones_like(P[0]),)+P[1:],IX,*B)
d,E,Q,_=run(P,IX,*B); v=np.r_[2e6,E]; pk=np.maximum.accumulate(v); print('水下最久',max((len(list(g)) for k,g in __import__('itertools').groupby(v<pk) if k))/261,'年；最大單日賠 %.1f%% 單月(21天) %.1f%%'%((v[1:]/v[:-1]-1).min()*100,(v[21:]/v[:-21]-1).min()*100),'保證金最多占 %.1f%%'%((Q@np.array([22000,6908])/E).max()*100), '口數最多',Q.max(0))
n=len(E); x=v[1:]/v[:-1]-1; print('t 值 %.2f'%(x.mean()/x.std()*n**.5))
