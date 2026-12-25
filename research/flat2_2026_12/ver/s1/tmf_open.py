"""微台（使用者下的）和大台（回測用的）08:45 第一筆差多少；前後幾分鐘價格的偏離。"""
import pandas as pd,numpy as np
K='/home/user/xswcde12345-byte/tw-kline-data/data/shioaji/'
def rd(s):
    x=pd.read_csv(f'{K}{s}/{s}_1m.csv.gz'); x['d']=x.datetime.str[:10]; x['t']=x.datetime.str[11:16]; return x
T,M,X=rd('TMFR1'),rd('MXFR1'),rd('TXFR1')
def at(x,t,c='open'): return x[x.t==t].set_index('d')[c]
a=pd.DataFrame({'TMF':at(T,'08:46'),'MXF':at(M,'08:46'),'TX':at(X,'08:46'),'c':at(X,'13:45','close'),'vol':at(T,'08:46','volume')}).dropna(); a=a[a.index>='2024-07-29']
for k in('TMF','MXF'):
    e=(a[k]/a.TX-1)*1e4; print(f'{k} 開盤價 − TX 開盤價：{len(e)} 天，平均 {e.mean():+.2f} bp，絕對值中位 {e.abs().median():.2f} bp、95% {e.abs().quantile(.95):.1f} bp、最大 {e.abs().max():.1f} bp；差超過 0.1% 的天數 {(e.abs()>10).sum()}')
e=(a.TMF-a.TX).abs().sort_values(ascending=False); print('差最多的幾天（點）',[(d,int(a.TMF[d]-a.TX[d]),int(a.vol[d])) for d in e.index[:6]])
print('微台 08:45 那一分鐘成交量 中位',a.vol.median(),'最少 5%',a.vol.quantile(.05))
# 10:00、22:30/23:00 也看一下
for t in ('10:01','13:44','22:31','23:01','21:31','22:01'):
    b=pd.DataFrame({'m':at(T,t),'x':at(X,t)}).dropna(); e=(b.m/b.x-1)*1e4; print(t,len(e),'絕對值中位 %.2f bp、95%% %.2f bp'%(e.abs().median(),e.abs().quantile(.95)))
