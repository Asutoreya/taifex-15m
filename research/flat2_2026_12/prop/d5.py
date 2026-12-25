"""D5 外國指數相對強弱：台股空手（或季線下）時，抱最強的外國指數（要在自己均線上），或 多最強／空最弱。pysystemtrade 期貨 1990～2024/3。訊號用前一天，再延一天。"""
import pandas as pd,numpy as np,warnings,itertools; warnings.filterwarnings('ignore')
PS='/home/user/robcarver17/pysystemtrade/data/futures/'; WD='/tmp/claude-0/s/639170154110/scratchpad/world/'; PK='/tmp/claude-0/s/639170154110/scratchpad/w/pack/'
def ps(n):
    m=pd.read_csv(PS+f'multiple_prices_csv/{n}.csv',index_col=0,parse_dates=True); a=pd.read_csv(PS+f'adjusted_prices_csv/{n}.csv',index_col=0,parse_dates=True).iloc[:,0]
    a=a.groupby(a.index.normalize()).last().dropna(); p=m.PRICE.groupby(m.index.normalize()).last().reindex(a.index).ffill(); r=a.diff()/p.shift(1); return r[r.abs()<.2]
L=['SP500','NASDAQ','DOW','RUSSELL','DAX','CAC','EUROSTX','FTSE100','NIKKEI','HANG','KOSPI','AEX','SMI','SPI200','MSCISING','TOPIX','FTSECHINAA','IBEX','OMX']
R={}
for n in L:
    try: R[n]=ps(n)
    except Exception as e: print('no',n)
R=pd.DataFrame(R); R=R[(R.index>='1995')&(R.index.dayofweek<5)]
tw=pd.read_csv(WD+'yahoo_tw/y_twii.csv',index_col=0,parse_dates=True); tw.columns=[c.lower() for c in tw.columns]; twc=tw.close.dropna(); dn=(twc<twc.rolling(60).mean()).astype(float); st=pd.read_csv(PK+'state.csv',parse_dates=['date']).set_index('date'); fl=((st.state=='flat')&(st.busy==0)).astype(float)
on=lambda s,ix:s.reindex(ix.union(s.index)).ffill().reindex(ix)
ix=R.index; D=(on(dn,ix).shift(1)==1); F=(on(fl,ix)==1)&(ix>='2015-06-15'); V=R.rolling(60,min_periods=30).std().shift(1)
c=(1+R.fillna(0)).cumprod().where(R.notna().cumsum()>0)
f=lambda y:'%+.2f/%+.0f%%'%(y.mean()/y.std()*252**.5,y.mean()*25200) if len(y)>30 and y.std()>0 else 'na'
print('等權全部指數（每檔調到 10%% 波動）：98-15 台股季線下 %s；空手 %s'%(f(((R/V*.1/252**.5).mean(axis=1))[D&(ix>='1998')&(ix<'2015-06-15')]),f(((R/V*.1/252**.5).mean(axis=1))[F&(ix<'2024-03-20')])))
for n in (20,60,120,250):
    mo=(c/c.shift(n)-1)/V; 
    for k in (1,3,5):
        rk=mo.rank(axis=1,ascending=False).shift(1); up=(c>c.rolling(200,min_periods=100).mean()).shift(1); vt=(.1/252**.5/V)
        top=(rk<=k).astype(float); tu=top*up.astype(float); nn=mo.notna().sum(axis=1).shift(1); lowk=mo.rank(axis=1,ascending=True).shift(1)<=k
        y1=(top*vt*R).sum(axis=1)/k; y2=(tu*vt*R).sum(axis=1)/k; y3=((top-lowk.astype(float))*vt*R).sum(axis=1)/k; o=[]
        for y in (y1,y2,y3): o.append('98-15下 %s 空手 %s 全部 %s'%(f(y[D&(ix>='1998')&(ix<'2015-06-15')]),f(y[F&(ix<'2024-03-20')]),f(y[ix>='1998'])))
        print(f'{n}日 前{k}名｜抱最強',o[0],'｜最強且在年線上',o[1],'｜多強空弱',o[2])
