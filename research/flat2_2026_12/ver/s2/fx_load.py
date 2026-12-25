"""8 個外國指數 1 分K（Oanda 2005～2020）→ 每天現貨時段的 [日, 分鐘] 矩陣。存 s2/fx_指數.npz。時間：檔案是 UTC，換成當地時間。"""
import sys,glob,re,numpy as np,pandas as pd
from multiprocessing import Pool
D='/home/user/futuresharks/financial-data/pyfinancialdata/data/currencies/oanda/'; O='/tmp/claude-0/s/639170154110/scratchpad/ver/s2/'
IX={'AU200_AUD':('Australia/Sydney',600,960),'JP225_USD':('Asia/Tokyo',540,900),'FR40_EUR':('Europe/Paris',540,1050),'NL25_EUR':('Europe/Amsterdam',540,1050),'UK100_GBP':('Europe/London',480,990),
    'SPX500_USD':('America/New_York',570,960),'NAS100_USD':('America/New_York',570,960),'US2000_USD':('America/New_York',570,960)}
def one(k):
    tz,a,b=IX[k]; L=[]
    for f in sorted(glob.glob(D+k+'/*/*.csv')): L.append(pd.read_csv(f,usecols=['time','open','high','low','close'],dtype={'open':'f4','high':'f4','low':'f4','close':'f4'}))
    x=pd.concat(L); t=pd.to_datetime(x['time'],format='%Y-%m-%d %H:%M:%S').dt.tz_localize('UTC').dt.tz_convert(tz); m=(t.dt.hour*60+t.dt.minute).values; d=t.dt.date.values.astype('datetime64[D]')
    w=np.abs(np.log(x['high'].values/x['low'].values)); pk=np.array([w[m==q].mean() if (m==q).any() else 0 for q in range(a-60,b+61)]); top=np.argsort(-pk)[:4]+a-60
    s=(m>=a)&(m<b); u,i=np.unique(d[s],return_inverse=True); M=np.full((4,len(u),b-a),np.nan,'f4')
    for c,n in enumerate(('open','high','low','close')): M[c][i,m[s]-a]=x[n].values[s]
    np.savez_compressed(O+f'fx_{k}.npz',d=u.astype(str),M=M); return k,len(u),str(u[0]),str(u[-1]),'波動最大的分鐘（當地）',[f'{q//60:02d}:{q%60:02d}' for q in top],'有資料的分鐘比例',round(float(np.isfinite(M[3]).mean()),2)
if __name__=='__main__':
    with Pool(2) as P:
        for r in P.imap_unordered(one,sys.argv[1:] or list(IX)): print(*r,flush=True)
