"""避險三腳的每日報酬（超額報酬，含期貨轉倉）：黃金、美元（放空歐元期貨，方向看 DXY）、美國 10 年債（公債期貨或殖利率期貨）。
期貨：pysystemtrade 的調整後價格到 2024/3；之後黃金＝GLD、公債＝IEF 扣掉 3 個月國庫券、歐元＝現貨＋利差。DXY、殖利率、3 個月利率：Yahoo。"""
import pandas as pd,numpy as np
C='/home/user/robcarver17/pysystemtrade/data/futures/'; Y='/tmp/ext/y/'
y=lambda k,c='close':pd.read_csv(Y+k+'.csv',parse_dates=['date']).set_index('date')[c].dropna()
def fut(n):
    d=lambda s:s.groupby(s.index.normalize()).last().dropna(); a=d(pd.read_csv(C+f'adjusted_prices_csv/{n}.csv',index_col=0,parse_dates=True).price); m=d(pd.read_csv(C+f'multiple_prices_csv/{n}.csv',index_col=0,parse_dates=True).PRICE).reindex(a.index).ffill(); r=(a.diff()/m.shift(1)); return r[r.index.dayofweek<5].dropna()
rf=(y('irx')/100/252)
def join(a,b): return pd.concat([a,b[b.index>a.index[-1]]])
ex=lambda k:(lambda p:p.pct_change()-rf.reindex(p.index).ffill())(y(k,'adj'))
GOLD=join(fut('GOLD'),ex('gld')); BOND=join(fut('US10'),ex('ief'))
eu=y('eurusd'); eu=eu[eu.index.dayofweek<5]; er=pd.Series(np.where(eu.index<'2024-07','0.0375',np.where(eu.index<'2025-01',.033,np.where(eu.index<'2025-07',.024,.02))).astype(float)/252,index=eu.index)
EURX=join(fut('EUR'),eu.pct_change()-(rf.reindex(eu.index).ffill()-er)); DXF=fut('DX')
DXY=y('dxy'); DXY=DXY[DXY.index.dayofweek<5]; TNX=y('tnx'); GP=(1+GOLD).cumprod()
gs=y('gld'); GSIG=pd.concat([(1+fut('GOLD')).cumprod()[:'2004-11-17'],gs])      # 訊號：GLD 價格；2004 以前用期貨
def leg(sigp,r,inv=False,N=100,span=40,tv=.10/3**.5,cap=3.,cost=2e-4,lag=1,sgn=1,always=False,on=None):
    s=sigp.dropna(); ma=s.rolling(N).mean(); o=((s<ma) if inv else (s>ma)).astype(float).where(ma.notna()) if on is None else on
    if always: o=ma.notna().astype(float)
    r=r.dropna(); o=o.reindex(r.index,method='ffill'); sd=r.ewm(span=span,min_periods=30).std(); w=(tv/(sd*252**.5)).clip(upper=cap*4 if inv else cap); p=(o*w).shift(lag); return (p*r*sgn-p.diff().abs().fillna(0)*cost).fillna(0),p
YR=-(TNX.diff())/100*7.       # 殖利率期貨：1 個百分點＝當作 7% 的名目（倍數最後會依波動調整，不影響結果）
own=lambda r:(1+r.dropna()).cumprod()
USD=-EURX; USDX=DXY.pct_change()                 # 訊號一律用同一條序列自己的價格：DXY 和歐元期貨的收盤時間不同，混用會偷看到隔天（夏普 0.9 → 0.3）
def three(N=100,span=40,lag=1,bond='fut',cm=1.,always=False,usd='eur'):
    k=dict(N=N,span=span,lag=lag,always=always); u={'eur':USD,'dx':DXF,'dxy':USDX}[usd].dropna(); u=u[u.abs()<.2]
    g=leg(own(GOLD),GOLD,cost=2e-4*cm,**k)[0]; x=leg(own(u),u,cost=1e-4*cm,**k)[0]
    b=leg(own(BOND),BOND,cost=1.5e-4*cm,**k)[0] if bond=='fut' else leg(TNX,YR,inv=True,cost=3.5e-4*cm,**k)[0]
    return pd.concat({'金':g,'美元':x,'債':b},axis=1,sort=True).fillna(0)
def st(r): r=r.dropna(); v=(1+r).cumprod(); return (v.iloc[-1]**(252/len(r))-1)*100,r.mean()/r.std()*252**.5,(v/v.cummax()-1).min()*100
f=lambda r:'年%5.1f%% 夏普%5.2f 回檔%6.1f%%'%st(r)
