"""目前 z≈+0.39 時，接下來 1～10 個交易日內外資期貨 z 碰到 +1.5 的機率（歷史上 z 落在附近的日子）。"""
import pandas as pd,numpy as np
f=pd.read_csv('/home/user/taifex-15m/data/foreign.csv',parse_dates=['date']).set_index('date'); n=f.net; ch=n-n.shift(5); z=ch/ch.shift(1).rolling(60).std()
print('最新 z',z.tail(4).round(2).to_dict())
v=z.dropna().values
for lo,hi in ((.1,.7),(-.1,.9),(-1.5,1.5)):
    o=[]
    for k in (1,2,3,4,5,10):
        ix=[i for i in range(len(v)-k) if lo<=v[i]<=hi]; o.append('%d天 %.0f%%'%(k,100*np.mean([v[i+1:i+1+k].max()>=1.5 for i in ix])))
    print('z 在 %.1f～%.1f（%d 天）'%(lo,hi,len(ix)),o)
