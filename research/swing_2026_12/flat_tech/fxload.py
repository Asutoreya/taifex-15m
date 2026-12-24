import numpy as np, pandas as pd, glob, sys, os
W=os.environ.get('TECHW',os.path.join(os.path.dirname(os.path.abspath(__file__)),'_cache'))+'/'; os.makedirs(W+'fx',exist_ok=True)
SRC=os.environ['FXSRC']+'/pyfinancialdata/data/currencies/oanda/'; OUT=W+'fx/'
for x in ('JP225_USD','NAS100_USD','SPX500_USD','UK100_GBP','FR40_EUR','AU200_AUD','US2000_USD','NL25_EUR'):
    fs=glob.glob(SRC+x+'/*/*.csv'); d=pd.concat([pd.read_csv(f,usecols=['time','open','high','low','close','volume']) for f in fs]); d['time']=pd.to_datetime(d.time); d=d.sort_values('time').drop_duplicates('time').reset_index(drop=True); d.to_pickle(OUT+x+'.pkl')
    q=d[d.time.dt.year>=2012]; h=q.groupby(q.time.dt.hour*100+q.time.dt.minute//30*30).volume.mean(); print(x,len(d),d.time.min(),d.time.max(),'｜每年分鐘數',d.groupby(d.time.dt.year).size().tolist(),'｜量最大的半小時(UTC)',h.sort_values().index[-3:].tolist())
