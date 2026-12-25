"""E1 VIX 期限結構：VIX/VIX3M（<1＝正價差）→ 放空／買進 VIX 期貨（pysystemtrade 連續月，2006～2024/3）。訊號延一天。單位：每 10% 目標波動。"""
import pandas as pd,numpy as np,warnings; warnings.filterwarnings('ignore')
PS='/home/user/robcarver17/pysystemtrade/data/futures/'; WD='/tmp/claude-0/s/639170154110/scratchpad/world/'; PK='/tmp/claude-0/s/639170154110/scratchpad/w/pack/'
def ps(n):
    m=pd.read_csv(PS+f'multiple_prices_csv/{n}.csv',index_col=0,parse_dates=True); a=pd.read_csv(PS+f'adjusted_prices_csv/{n}.csv',index_col=0,parse_dates=True).iloc[:,0]
    a=a.groupby(a.index.normalize()).last().dropna(); m=m.groupby(m.index.normalize()).last().reindex(a.index); p=m.PRICE.ffill(); return pd.DataFrame({'r':a.diff()/p.shift(1),'p':p,'carry':m.CARRY})
def rd(f):
    x=pd.read_csv(WD+f); x.columns=[c.lower() for c in x.columns]; dc=[c for c in x.columns if 'date' in c or 'time' in c][0]; x[dc]=pd.to_datetime(x[dc]); return pd.to_numeric(x.set_index(dc).close,errors='coerce').dropna()
v=rd('cboe/cboe_VIX.csv'); v3=rd('cboe/cboe_VIX3M.csv'); tw=pd.read_csv(WD+'yahoo_tw/y_twii.csv',index_col=0,parse_dates=True); tw.columns=[c.lower() for c in tw.columns]; twc=tw.close.dropna(); dn=(twc<twc.rolling(60).mean()).astype(float); st=pd.read_csv(PK+'state.csv',parse_dates=['date']).set_index('date'); fl=((st.state=='flat')&(st.busy==0)).astype(float)
on=lambda s,ix:s.reindex(ix.union(s.index)).ffill().reindex(ix)
f=lambda y:'%+.2f/%+.0f%%/最差日%.0f%%/回檔%.0f%%'%(y.mean()/y.std()*252**.5,y.mean()*25200,y.min()*100,(((1+y).cumprod()/(1+y).cumprod().cummax()).min()-1)*100) if len(y)>30 and y.std()>0 else 'na'

g=lambda y:'%+.2f/%+.0f%%/回檔%.0f%%'%(y.mean()/y.std()*252**.5,y.mean()*25200,(((1+y).cumprod()/(1+y).cumprod().cummax()).min()-1)*100) if len(y)>30 and y.std()>0 else 'na'
for n in ('VIX','V2X'):
    d=ps(n); d=d[d.r.abs()<1]; ix=d.index; vol=d.r.rolling(60,min_periods=30).std(); D=on(dn,ix).shift(1)==1; F=(on(fl,ix)==1)&(ix>='2015-06-15'); R0=on(v,ix)/on(v3,ix)
    for lag in (1,2,3):
        ra=R0.shift(lag); vv=vol.shift(lag)
        for th in (.95,1.0,1.05,1.1):
            y=((ra>th).astype(float)*d.r*(.1/252**.5/vv)-((ra>th).astype(float).diff().abs())*.002*(.1/252**.5/vv)).dropna(); q=y.index; ev=((ra>th).astype(int).diff()==1).reindex(q); print(n,f'延遲{lag} 買進 >{th} 全部',g(y),'06-12',g(y[q<'2013']),'13-18',g(y[(q>='2013')&(q<'2019')]),'19-24',g(y[q>='2019']),'｜台股季線下',g(y[D.reindex(q)]),'｜空手',g(y[F.reindex(q)]),'進場次數',int(ev.sum()),'空手持有天',int(((ra>th).reindex(q)&F.reindex(q)).sum()))
        y=(np.where(ra<1,-1,1)*d.r*(.1/252**.5/vv)).dropna() if False else pd.Series(np.where(ra<1,-1.,1.)*d.r.values*(.1/252**.5/vv).values,index=ix).dropna(); q=y.index; print(n,f'延遲{lag} <1 空、>1 多 全部',g(y),'｜台股季線下',g(y[D.reindex(q)]),'｜空手',g(y[F.reindex(q)]))
# 逐筆：空手期間 VIX/VIX3M>1 的買進報酬
d=ps('VIX'); ix=d.index; ra=(on(v,ix)/on(v3,ix)).shift(2); F=(on(fl,ix)==1)&(ix>='2015-06-15'); m=(ra>1)&F; print('空手且 >1 逐年 VIX 期貨日報酬合計%',(d.r[m]*100).groupby(d.index[m].year).agg(['sum','count']).round(0).T.to_string())
x=np.sort(d.r[m].dropna().values)[::-1]; print('日數',len(x),'平均%.2f%% 拿掉最好5天 %.2f%%'%(x.mean()*100,x[5:].mean()*100))
