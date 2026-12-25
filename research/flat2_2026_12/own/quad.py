"""季線下但年線上（多頭回檔）值不值得抱一點？用很多市場的長期資料，不只台灣。季線＝60 日、年線＝200 日，前一天收盤決定、隔天報酬。"""
import pandas as pd,numpy as np,glob,os,warnings; warnings.filterwarnings('ignore')
PS='/home/user/robcarver17/pysystemtrade/data/futures/'; WD='/tmp/claude-0/s/639170154110/scratchpad/world/'
def ps(n):
    m=pd.read_csv(PS+f'multiple_prices_csv/{n}.csv',index_col=0,parse_dates=True); a=pd.read_csv(PS+f'adjusted_prices_csv/{n}.csv',index_col=0,parse_dates=True).iloc[:,0]
    a=a.groupby(a.index.normalize()).last().dropna(); p=m.PRICE.groupby(m.index.normalize()).last().reindex(a.index).ffill(); r=a.diff()/p.shift(1); return r.dropna()
def yh(f):
    x=pd.read_csv(WD+f,index_col=0,parse_dates=True); x.columns=[c.lower() for c in x.columns]; return x
eq={}
for n in ['SP500','NASDAQ','DOW','RUSSELL','DAX','CAC','EUROSTX','FTSE100','NIKKEI','HANG','KOSPI','AEX','SMI','SPI200','MSCISING','TOPIX','FTSECHINAA','MSCIEMASIA','IBEX','MIB','OMX','BOVESPA']:
    try: r=ps(n); eq['f_'+n]=r
    except Exception as e: print('no',n,e)
for n,f in dict(TWII='yahoo_tw/y_twii.csv',SPX='yahoo_us/y_us_spx.csv',IXIC='yahoo_us/y_us_ixic.csv',SOX='yahoo_us/y_us_sox.csv',N225='yahoo_us/y_as_n225.csv',KS11='yahoo_us/y_as_ks11.csv',HSI='yahoo_us/y_as_hsi.csv',SSE='yahoo_us/y_as_sse.csv',EWT='yahoo_us/y_us_ewt.csv').items():
    x=yh(f); c=x['close'].dropna(); eq[n]=c.pct_change().dropna()
rows=[]
for k,r in eq.items():
    r=r[(abs(r)<.35)]; r=r[r.index>='1985']; c=(1+r).cumprod(); a=(c>c.rolling(60).mean()).shift(1); b=(c>c.rolling(200).mean()).shift(1); ok=c.rolling(200).mean().shift(1).notna(); o=[k,str(r.index[0])[:4]]
    for A,B in ((1,1),(1,0),(0,1),(0,0)):
        m=ok&(a==bool(A))&(b==bool(B)); q=r[m]; o+=[len(q),q.mean()*25200,q.mean()/q.std()*252**.5]
    rows.append(o)
d=pd.DataFrame(rows,columns=['mkt','from']+[f'{p}{q}' for p in('季上年上','季上年下','季下年上','季下年下') for q in('n','%','S')]); pd.set_option('display.width',240); pd.set_option('display.unicode.east_asian_width',True); print(d.round(2).to_string())
S=d[[c for c in d if c.endswith('S')]]; print('各市場夏普平均',S.mean().round(2).to_dict(),'中位',S.median().round(2).to_dict()); P=d[[c for c in d if c.endswith('%')]]; print('年化平均',P.mean().round(1).to_dict())
