"""獨立重算：不用任何專案程式，只讀原始 CSV，核對 events.py 第一、二節。"""
import pandas as pd, numpy as np
import os; R=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','data')+'/'; H=os.environ.get('OLDF','/home/user/joshua6300018/taifex_crawler/history_data')+'/'
f=pd.read_csv(R+'foreign.csv',parse_dates=['date']).set_index('date')['net']
o=[pd.read_csv(H+x,header=None,names=['date','v'],usecols=[0,1]) for x in ('TXF_Foreign.csv','MXF_Foreign.csv')]
o=[x.assign(date=pd.to_datetime(x.date,format='mixed')).drop_duplicates('date',keep='last').set_index('date')['v'].astype(float) for x in o]
old=(o[0]+o[1]/4).dropna(); net=pd.concat([old[old.index<f.index[0]],f]).sort_index()
ch=net.diff(5); z=(ch/ch.shift(1).rolling(60,min_periods=40).std(ddof=0)).round(2).dropna()
t=pd.concat([pd.read_csv(R+'hist/tx_1d.csv',parse_dates=['time']),pd.read_csv(R+'tx_1d.csv',parse_dates=['time'])]).drop_duplicates('time',keep='last').set_index('time').sort_index()
op=t.open; ret=lambda k:(op.shift(-1-k)/op.shift(-1)-1)*100
def ev(s,th=1.5,G=5):
    a=(z*s>=th); first=a&~a.shift(1,fill_value=False); pos=pd.Series(np.arange(len(z)),z.index)
    last=pos.where(z*s<=-th).ffill(); g=(pos-last)
    return z.index[first&(g<=G)],z.index[first&~(g<=G)]
for s,nm in ((-1,'翻空後放空'),(1,'翻多後做多')):
    for th in (1.5,2.):
        a,b=ev(s,th); print(nm,f'|z|≥{th}',f'快 {len(a)} 慢 {len(b)}',' '.join(f'{k}天 {(ret(k).reindex(a)*s).mean():+.2f}/{(ret(k).reindex(b)*s).mean():+.2f}' for k in (1,2,5,10,20)))
