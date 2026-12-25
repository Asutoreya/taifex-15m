"""G 美國散戶（NonRept）2 週變化 z ≤ −1.5 之後買：NQ／ES／道瓊／羅素 各自的散戶 → 各指數、費半、加權。TFF 2006/6～2026/12（2006～2010/6 是規則沒用過的年份）。1999～2006 的舊報告不在本機。
公布：週二部位、週五公布 → 台股下週一（指數用下個交易日收盤進）。"""
import pandas as pd,numpy as np,sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/prop')
from lib import tstat,S,FLAT,NOPOS,DATES
W=S+'world/'
def rd(p):
    x=pd.read_csv(p); x.columns=[c.lower() for c in x.columns]; dc=[c for c in x.columns if 'date' in c][0]; x[dc]=pd.to_datetime(x[dc]); s=x.drop_duplicates(dc).set_index(dc); return pd.to_numeric(s['close'],errors='coerce').dropna()
PX={'加權':rd(W+'yahoo_tw/y_twii.csv'),'那斯達克':rd(W+'yahoo_us/y_us_ixic.csv'),'費半':rd(W+'yahoo_us/y_us_sox.csv'),'標普':rd(W+'yahoo_us/y_us_spx.csv'),'日經':rd(W+'yahoo_us/y_as_n225.csv'),'韓國':rd(W+'yahoo_us/y_as_ks11.csv')}
d=pd.read_csv('/home/user/taifex-15m/data/hist/cftc_tff.csv',low_memory=False); d['date']=pd.to_datetime(d['Report_Date_as_YYYY-MM-DD'],errors='coerce',format='mixed'); d['n']=pd.to_numeric(d.NonRept_Positions_Long_All,errors='coerce')-pd.to_numeric(d.NonRept_Positions_Short_All,errors='coerce')
def ser(names): x=pd.concat([d[d.Market_and_Exchange_Names.str.strip()==n].drop_duplicates('date').set_index('date').n for n in names]).sort_index(); return x[~x.index.duplicated()]
C={'NQ':ser(['NASDAQ-100 STOCK INDEX (MINI) - CHICAGO MERCANTILE EXCHANGE','NASDAQ MINI - CHICAGO MERCANTILE EXCHANGE']),'NQ合併':ser(['NASDAQ-100 Consolidated - CHICAGO MERCANTILE EXCHANGE']),'ES':ser(['E-MINI S&P 500 STOCK INDEX - CHICAGO MERCANTILE EXCHANGE','E-MINI S&P 500 - CHICAGO MERCANTILE EXCHANGE']),'道瓊':ser(['DOW JONES INDUSTRIAL AVG- x $5 - CHICAGO BOARD OF TRADE','DJIA x $5 - CHICAGO BOARD OF TRADE']),'羅素':ser(['Russell 2000 Stock Index (Mini) - Chicago Mercantile Exchange','RUSSELL 2000 MINI INDEX FUTURE - ICE FUTURES U.S.','E-MINI RUSSELL 2000 INDEX - CHICAGO MERCANTILE EXCHANGE','RUSSELL E-MINI - CHICAGO MERCANTILE EXCHANGE'])}
def zk(n,k=2,w=52): c=n.diff(k); sd=c.rolling(w,min_periods=26).std().shift(1); return c/sd
fl=pd.Series(FLAT,index=pd.to_datetime(DATES)); 
def ev(z,px,h,th,a,b,flat=None):
    out=[]; base=[]; ix=px.index
    for t,v in z.dropna().items():
        if not (a<=t<b): continue
        j=ix.searchsorted(t+pd.Timedelta(days=3),side='right')      # 週五之後第一個交易日
        if j+h>=len(ix): continue
        r=(px.iloc[j+h]/px.iloc[j]-1)*100
        if flat is not None and not bool(fl.reindex([ix[j]]).fillna(False).iloc[0]): continue
        base.append(r); 
        if v<=th: out.append(r)
    return np.array(out),np.array(base)
P_=[('2006/6～2010/5（沒用過）','2006-06-01','2010-06-15'),('2010/6～2018/8','2010-06-15','2018-08-08'),('2018/8～','2018-08-08','2027-01-01')]
for k,n in C.items():
    z=zk(n); print('==',k,z.dropna().index[0].date(),'z≤−1.5 次數',(z<=-1.5).sum())
    for tgt in ('加權','那斯達克','費半','標普','日經'):
        o=[]
        for lab,a,b in P_:
            for h in (5,10):
                x,bs=ev(z,PX[tgt],h,-1.5,pd.Timestamp(a),pd.Timestamp(b)); o.append(f'{h}日 {len(x)}次 {x.mean():+.2f}%（平常{bs.mean():+.2f}，t差{(x.mean()-bs.mean())/(bs.std()/len(x)**.5):.1f}）' if len(x)>2 else f'{h}日 {len(x)}次')
            o.append('｜')
        print('  ',tgt,' '.join(o))
print('== 只看台股空手的日子（2015/6～），NQ 散戶 z≤−1.5，之後 5／10 日')
for tgt in ('加權','那斯達克','費半'):
    for th in (-1.,-1.25,-1.5,-1.75,-2.):
        o=[]
        for h in (5,10): x,bs=ev(zk(C['NQ']),PX[tgt],h,th,pd.Timestamp('2015-06-15'),pd.Timestamp('2027-01-01'),1); o.append(f'{h}日 {len(x)}次 {x.mean():+.2f}%（空手平常 {bs.mean():+.2f}，{len(bs)}週）' if len(x) else f'{h}日 0次')
        print('  ',tgt,th,' '.join(o))
print('== z 門檻整片（NQ、ES、道瓊、羅素 的散戶 × 五個標的 × 5/10/20 日 × 門檻 −1～−2）：比平常多多少，各時期中位數')
for lab,a,b in P_:
    q=[]; 
    for k,n in C.items():
        if k=='NQ合併': continue
        for tgt in ('加權','那斯達克','費半','標普'):
            for h in (5,10,20):
                for th in (-1.,-1.25,-1.5,-1.75,-2.): x,bs=ev(zk(n),PX[tgt],h,th,pd.Timestamp(a),pd.Timestamp(b)); q.append((k,tgt,h,th,x.mean()-bs.mean() if len(x)>4 else np.nan))
    q=pd.DataFrame(q,columns=['k','t','h','th','d']); print(lab,'中位 %+.2f%%，正的比例 %.0f%%'%(q.d.median(),(q.d>0).mean()*100),q.groupby('k').d.median().round(2).to_dict(),q.groupby('t').d.median().round(2).to_dict())
