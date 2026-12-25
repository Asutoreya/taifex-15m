"""條件機率：從 12/24 的實際淨部位出發，接下來每天的單日變化用歷史單日變化（近一年標準化後再放大到現在的波動）重抽，算 12/28～12/31 內 z 碰到 +1.5 或 −1.5 的機率。"""
import pandas as pd,numpy as np
f=pd.read_csv('/home/user/taifex-15m/data/foreign.csv',parse_dates=['date']).set_index('date'); n=f.net.values.astype(float); print('最近淨部位',dict(zip(f.index[-8:].strftime('%m/%d'),n[-8:].round(0))))
d=np.diff(n); sd=pd.Series(d).rolling(60).std().values; u=(d[60:]/sd[59:-1]); u=u[np.isfinite(u)]; now=np.std(d[-60:],ddof=1); print('近 60 日單日變化標準差',round(now)); rng=np.random.default_rng(1); hit=np.zeros((4,2)); N=40000
base=n[-70:]
B=len(u)-4
for b in range(N):
    i=rng.integers(0,B); x=np.r_[base,base[-1]+np.cumsum(u[i:i+4]*now)]; c=x[5:]-x[:-5]; up=dn=False
    for k in range(4):
        j=len(c)-4+k; s=c[j-60:j].std(ddof=1); z=c[j]/s; up|=z>=1.5; dn|=z<=-1.5; hit[k]+=[up,dn]
print('到 12/28、29、30、31 為止 z≥+1.5：',(hit[:,0]/N*100).round(0),'｜z≤−1.5：',(hit[:,1]/N*100).round(0))
