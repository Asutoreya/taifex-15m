"""OANDA 1 分K（2005～2020/5，UTC）：存成 npz；依某個當地時間取價。"""
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/prop')
from lib import *
import glob
SRC='/home/user/futuresharks/financial-data/pyfinancialdata/data/currencies/oanda/'
INS='SPX500_USD NAS100_USD US2000_USD JP225_USD AU200_AUD UK100_GBP FR40_EUR NL25_EUR XAU_USD WTICO_USD NATGAS_USD USB10Y_USD DE10YB_EUR UK10YB_GBP EUR_USD GBP_USD AUD_USD USD_CAD CORN_USD SOYBN_USD WHEAT_USD SUGAR_USD EUR_JPY AUD_JPY'.split()
def fx(k):
    f=CA+f'fx_{k}.npz'
    if not os.path.exists(f):
        fs=sorted(glob.glob(SRC+k+'/*/*.csv')); d=pd.concat([pd.read_csv(x,usecols=['time','open','high','low','close','volume']) for x in fs]); d['time']=pd.to_datetime(d.time,errors='coerce'); d=d.dropna().sort_values('time').drop_duplicates('time')
        t=(d.time.values.astype('datetime64[m]').astype(np.int64)); np.savez(f,t=t,o=d.open.values,h=d.high.values,l=d.low.values,c=d.close.values,v=d.volume.values)
    z=np.load(f); return {a:z[a] for a in z.files}
def tmin(dates,hhmm,tz,dayoff=0):
    """當地日期＋時刻 → UTC 分鐘數。"""
    i=pd.DatetimeIndex(dates)+pd.Timedelta(days=dayoff)+pd.Timedelta(hours=hhmm//100,minutes=hhmm%100); u=i.tz_localize(tz,ambiguous=True,nonexistent='shift_forward').tz_convert('UTC').tz_localize(None); return u.values.astype('datetime64[m]').astype(np.int64)
def pat(X_,tt,stale=15):
    """tt 時刻以前最後一筆收盤（不含 tt 那一分鐘），超過 stale 分鐘就算沒有。"""
    j=np.searchsorted(X_['t'],tt)-1; ok=(j>=0); r=np.full(len(tt),np.nan); jj=np.where(ok,j,0); g=ok&(tt-X_['t'][jj]<=stale); r[g]=X_['c'][jj[g]]; return r
if __name__=='__main__':
    for k in INS:
        X_=fx(k); m=X_['t']%1440; y=X_['t'].astype('datetime64[m]').astype('datetime64[Y]').astype(int)+1970; q=y>=2010; h=np.bincount((m[q]//30),X_['v'][q],minlength=48); print(k,len(m),y.min(),y.max(),'量最大的半小時(UTC)',[f'{i//2:02d}:{i%2*30:02d}' for i in np.argsort(-h)[:3]],'每年千根',(np.bincount(y-2005)/1000).round().astype(int).tolist())
