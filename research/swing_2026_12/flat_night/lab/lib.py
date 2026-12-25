"""資料庫：把所有標的整理成「每天的報酬」。US/全球＝美股日期（當天收盤 ÷ 前一天收盤）；台灣＝台股日期。"""
import pandas as pd, numpy as np, json, os, warnings
warnings.filterwarnings('ignore')
W='/home/claude/work/world/'; PS='/home/claude/robcarver17/pysystemtrade/data/futures/'; REPO='/home/claude/work/repo/'
def yh(f,adj=False):
    x=pd.read_csv(W+f); x['date']=pd.to_datetime(x['date']); x=x.set_index('date').sort_index(); x=x[~x.index.duplicated(keep='last')]
    for c in('open','high','low','close','adjclose'): x[c]=pd.to_numeric(x[c],errors='coerce')
    x=x[x.close>0]
    if adj:
        k=x.adjclose/x.close
        for c in('open','high','low','close'): x[c]=x[c]*k
    return x
def ps_adj(n):
    """pysystemtrade 換月調整價（價差法）＋真實價格 → 每天報酬＝調整價變化 ÷ 前一天真實價格。取每天最後一筆。"""
    a=pd.read_csv(PS+f'adjusted_prices_csv/{n}.csv'); a.columns=['t','p']; a['t']=pd.to_datetime(a['t'])
    m=pd.read_csv(PS+f'multiple_prices_csv/{n}.csv',usecols=['DATETIME','PRICE','CARRY','PRICE_CONTRACT','CARRY_CONTRACT']); m['t']=pd.to_datetime(m['DATETIME'])
    a=a.dropna(); a['d']=a.t.dt.normalize(); m=m.dropna(subset=['PRICE']); m['d']=m.t.dt.normalize()
    A=a.groupby('d').p.last(); P=m.groupby('d').PRICE.last(); A=A[A.index.dayofweek<5]; P=P.reindex(A.index).ffill()
    r=A.diff()/P.shift(1).abs()
    mm=m.dropna(subset=['CARRY']).groupby('d').last()
    yrs=((mm.CARRY_CONTRACT//10000-mm.PRICE_CONTRACT//10000)+((mm.CARRY_CONTRACT//100%100)-(mm.PRICE_CONTRACT//100%100))/12)
    c=((mm.PRICE-mm.CARRY)/mm.PRICE/yrs.replace(0,np.nan)).reindex(A.index)   # 年化 carry（正＝順風）
    return pd.DataFrame({'adj':A,'px':P,'r':r,'carry':c})
