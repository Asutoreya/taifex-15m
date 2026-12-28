import numpy as np, pandas as pd, glob, sys
S='/home/user/futuresharks/financial-data/pyfinancialdata/data/currencies/oanda/'
x=sys.argv[1]; fs=glob.glob(S+x+'/*/*.csv'); d=pd.concat([pd.read_csv(f,usecols=['time','open','high','low','close']) for f in fs]); d['time']=pd.to_datetime(d.time); d=d.sort_values('time').drop_duplicates('time').reset_index(drop=True); d.to_pickle('/tmp/w/cache/fx/'+x+'.pkl'); print(x,len(d),d.time.min(),d.time.max())
