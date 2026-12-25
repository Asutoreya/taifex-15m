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
for n in ('VIX','V2X'):
    d=ps(n); d=d[d.r.abs()<1]; ix=d.index; ra=(on(v,ix)/on(v3,ix)).shift(1); vol=d.r.rolling(60,min_periods=30).std().shift(1); D=on(dn,ix).shift(1)==1; F=(on(fl,ix)==1)&(ix>='2015-06-15')
    print(n,ix[0].date(),ix[-1].date(),'原始報酬（放空，未調波動）',f(-d.r))
    for th in (.85,.9,.95,1.0,9):
        y=(-(ra<th).astype(float)*d.r*(.1/252**.5/vol)).dropna(); q=y.index; Dq=D.reindex(q); Fq=F.reindex(q); print(f'  放空，VIX/VIX3M<{th}：全部',f(y),'｜台股季線下',f(y[Dq]),'｜空手',f(y[Fq]),'持有比例 空手 %.0f%%'%((ra<th).reindex(q)[Fq].mean()*100))
    for th in (1.0,1.05):
        y=((ra>th).astype(float)*d.r*(.1/252**.5/vol)).dropna(); q=y.index; print(f'  買進，VIX/VIX3M>{th}：全部',f(y),'｜台股季線下',f(y[D.reindex(q)]),'｜空手',f(y[F.reindex(q)]))
