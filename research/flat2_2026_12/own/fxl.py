"""8 個外國指數 1 分K（futuresharks，OANDA，2005～2020/5）→ 現貨交易時段的 [日, 分] 矩陣。每檔一個程序。"""
import sys,glob,numpy as np,pandas as pd
SRC='/home/user/futuresharks/financial-data/pyfinancialdata/data/currencies/oanda/'; OUT='/tmp/claude-0/s/639170154110/scratchpad/w/fx/'
M={'JP225_USD':('Asia/Tokyo',(9,0),(15,0)),'AU200_AUD':('Australia/Sydney',(10,0),(16,0)),'FR40_EUR':('Europe/Paris',(9,0),(17,30)),'NL25_EUR':('Europe/Amsterdam',(9,0),(17,30)),'UK100_GBP':('Europe/London',(8,0),(16,30)),'SPX500_USD':('America/New_York',(9,30),(16,0)),'NAS100_USD':('America/New_York',(9,30),(16,0)),'US2000_USD':('America/New_York',(9,30),(16,0))}
x=sys.argv[1]; tz,op,cl=M[x]; fs=sorted(glob.glob(SRC+x+'/*/*.csv')); d=pd.concat([pd.read_csv(f,usecols=['time','open','high','low','close'],dtype={k:'float32' for k in('open','high','low','close')}) for f in fs]); d['time']=pd.to_datetime(d.time); d=d.sort_values('time').drop_duplicates('time')
t=d.time.dt.tz_localize('UTC').dt.tz_convert(tz); k=(t.dt.hour*60+t.dt.minute).to_numpy()-(op[0]*60+op[1]); n=(cl[0]-op[0])*60+cl[1]-op[1]; m=(k>=0)&(k<n)&(t.dt.weekday<5).to_numpy(); day=t.dt.normalize().dt.tz_localize(None).to_numpy()[m]; ud,di=np.unique(day,return_inverse=True); k=k[m]; A={}
for c in ('open','high','low','close'): q=np.full((len(ud),n),np.nan,dtype='float32'); q[di,k]=d[c].to_numpy()[m]; A[c[0]]=q
good=(~np.isnan(A['c'])).sum(1)>60; ud=ud[good]; A={c:v[good] for c,v in A.items()}
F=pd.DataFrame(A['c']).T.ffill().T.values; F=np.where(np.isnan(F),np.nan,F); prev=np.c_[np.full(len(ud),np.nan),F[:,:-1]]; miss=np.isnan(A['c'])
for c in 'ohl': A[c][miss]=prev[miss]
A['c']=F; np.savez(OUT+x+'.npz',dates=ud.astype('datetime64[D]').astype(str),**A); print(x,len(ud),ud[0],ud[-1],n)
