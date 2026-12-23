"""外匯研究的資料：聯準會 H.10 匯率與利率（FRED）、台銀即期買賣價（FinMind，2006 起）、加權指數與黃金（Yahoo）。沒有就下載到 health/_cache/。
FRED 的台幣晚幾天才更新，最後三天（2026/12/21～23）補台北收盤。"""
import os, json, urllib.request
import numpy as np, pandas as pd, warnings; warnings.filterwarnings('ignore')
C=os.path.join(os.path.dirname(os.path.abspath(__file__)),'_cache'); os.makedirs(os.path.join(C,'fred'),exist_ok=True); END='2026-12-23'
def get(url): return urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0'}),timeout=60).read().decode()
def fred(s):
    p=os.path.join(C,'fred',s+'.csv')
    if not os.path.exists(p): open(p,'w').write(get('https://fred.stlouisfed.org/graph/fredgraph.csv?id='+s))
    d=pd.read_csv(p); return pd.to_numeric(d[s],errors='coerce').set_axis(pd.to_datetime(d.iloc[:,0])).dropna()[:END]
def yahoo(name,sym):
    p=os.path.join(C,name+'.csv')
    if not os.path.exists(p):
        r=json.loads(get(f'https://query1.finance.yahoo.com/v8/finance/chart/{sym}?period1=0&period2=1800000000&interval=1d'))['chart']['result'][0]
        pd.DataFrame({'date':pd.to_datetime(np.array(r['timestamp'])+r['meta']['gmtoffset'],unit='s').strftime('%Y-%m-%d'),'close':r['indicators']['quote'][0]['close']}).dropna().to_csv(p,index=False)
    return pd.read_csv(p,parse_dates=['date']).set_index('date')['close'].astype(float).sort_index()[:END]
def bank():
    p=os.path.join(C,'fm_usd.json')
    if not os.path.exists(p): open(p,'w').write(get('https://api.finmindtrade.com/api/v4/data?dataset=TaiwanExchangeRate&data_id=USD&start_date=2006-01-01'))
    d=pd.DataFrame(json.load(open(p))['data']); d['date']=pd.to_datetime(d.date); d=d.set_index('date').sort_index()[:END]; return d[(d.spot_buy>0)&(d.spot_sell>0)]
TWD=fred('DEXTAUS'); TWD=pd.concat([TWD[:'2026-12-18'],pd.Series([33.032,33.12,33.096],pd.to_datetime(['2026-12-21','2026-12-22','2026-12-23']))]); TB3=fred('DTB3'); TWII=yahoo('twii','%5ETWII')
BANK=bank(); MID=(BANK.spot_buy+BANK.spot_sell)/2
def on(s,days): return s.reindex(days.union(s.index)).ffill().reindex(days)
def carry(days,y=247): return (on(TB3,days)-.2).clip(lower=0).fillna(0)/100/y          # 美元利息：3 個月國庫券 − 0.2%
def brk(f,a=60,b=30):          # 美元趨勢：創 a 日新高＝1、創 b 日新低＝0
    s=pd.Series(np.nan,f.index); s[f>=f.rolling(a).max()]=1; s[f<=f.rolling(b).min()]=0; return s.ffill().fillna(0)
sh=lambda r:r.mean()/r.std()*252**.5
dd=lambda r:(lambda v:((v/v.cummax()).min()-1)*100)((1+r).cumprod())
