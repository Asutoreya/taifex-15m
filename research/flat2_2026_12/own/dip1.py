"""多頭回檔買進（Connors RSI2，2009 年出版的參數）在美股／各市場的長期表現，以及台灣規則空手的日子表現如何。
訊號看美股收盤 D-1，持有 D 的美股一天（台北 08:45 用期交所美股期貨換），成本來回 0.04%。"""
import pandas as pd,numpy as np,warnings; warnings.filterwarnings('ignore')
import importlib.util,sys
WD='/tmp/claude-0/s/639170154110/scratchpad/world/'; PK='/tmp/claude-0/s/639170154110/scratchpad/w/pack/'; PS='/home/user/robcarver17/pysystemtrade/data/futures/'
def yh(f): x=pd.read_csv(WD+f,index_col=0,parse_dates=True); x.columns=[c.lower() for c in x.columns]; return x
def ps(n):
    m=pd.read_csv(PS+f'multiple_prices_csv/{n}.csv',index_col=0,parse_dates=True); a=pd.read_csv(PS+f'adjusted_prices_csv/{n}.csv',index_col=0,parse_dates=True).iloc[:,0]
    a=a.groupby(a.index.normalize()).last().dropna(); p=m.PRICE.groupby(m.index.normalize()).last().reindex(a.index).ffill(); r=a.diff()/p.shift(1); return r.dropna()
def rsi(c,n):
    d=c.diff(); u=d.clip(lower=0).ewm(alpha=1/n,adjust=False).mean(); w=(-d.clip(upper=0)).ewm(alpha=1/n,adjust=False).mean(); return 100*u/(u+w)
def dip(c,th=10,ma=200,ex=5):
    r2=rsi(c,2); up=c>c.rolling(ma).mean() if ma else pd.Series(True,c.index); x=c>c.rolling(ex).mean(); p=np.zeros(len(c)); s=0
    a,b,u=(r2<th).values,x.values,up.values
    for i in range(len(c)):
        if s and b[i]: s=0
        if not s and a[i] and u[i]: s=1
        p[i]=s
    return pd.Series(p,c.index)
st=pd.read_csv(PK+'state.csv',parse_dates=['date']).set_index('date')
twii=yh('yahoo_tw/y_twii.csv')['close'].dropna()
def mask(ix):
    f=((st.state=='flat')&(st.busy==0)).astype(float); return (f.reindex(ix.union(f.index)).ffill().reindex(ix)==1)&(ix>=st.index[0])
def proxy(ix):    # 2015/6 以前：台股收盤在 60 日線下（前一天收盤決定）
    f=(twii<twii.rolling(60).mean()).shift(1).astype(float); return (f.reindex(ix.union(f.index)).ffill().reindex(ix)==1)
def show(nm,r,pos,cost=.0002):
    y=pos.shift(1).fillna(0)*r-pos.diff().abs().shift(1).fillna(0)*cost; ix=r.index
    def s(m): z=y[m]; inn=pos.shift(1)[m].mean(); v=(1+z).cumprod(); return '%5d日 持有%3.0f%% 年%6.1f%% 夏普%5.2f 回檔%6.1f%%'%(m.sum(),inn*100,z.mean()*25200,z.mean()/(z.std()+1e-12)*252**.5,((v/v.cummax()).min()-1)*100)
    fl=mask(ix); px=proxy(ix)
    print('%-9s 全部<2009 %s ｜ 2009起 %s ｜ 台灣空手15-26 %s ｜ 1998-2015台股季線下 %s'%(nm,s(ix<'2009'),s(ix>='2009'),s(fl),s(px&(ix>='1998')&(ix<'2015-06-15'))))
M={'SPX':yh('yahoo_us/y_us_spx.csv')['close'],'IXIC':yh('yahoo_us/y_us_ixic.csv')['close'],'SOX':yh('yahoo_us/y_us_sox.csv')['close'],'TWII':twii,'N225':yh('yahoo_us/y_as_n225.csv')['close'],'KS11':yh('yahoo_us/y_as_ks11.csv')['close'],'HSI':yh('yahoo_us/y_as_hsi.csv')['close']}
rf=(yh('yahoo_us/y_us_irx.csv').close/100)
for th,ma,ex in ((10,200,5),(5,200,5),(20,200,5),(10,0,5),(10,200,10)):
    print('== RSI2<%d 年線%s 站上%d日出'%(th,ma,ex))
    for k,c in M.items():
        c=c.dropna(); c=c[c.index>='1985']; r=c.pct_change().fillna(0); r=r-rf.reindex(c.index,method='ffill').shift(1).fillna(0)/252; show(k,r,dip(c,th,ma,ex))
