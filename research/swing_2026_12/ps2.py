"""條件 × 出場方式：第 2 天收盤後決定要不要續抱，報酬從第 2 天回補價（O[x+2]）算起。"""
from live_backtest import *
import datetime as dt
Wd=data.W
def yh(f,k='close'):
    return {r['date']:float(r[k]) for r in csv.DictReader(open(Wd+f)) if r[k] not in('','nan')}
class SR:   # 日期序列：取 < d 的最後一筆（美股）或 <= d（台股）
    def __init__(s,m): s.d=sorted(m); s.v=np.array([m[x] for x in s.d])
    def i(s,d,inc=False): return (bisect.bisect_right if inc else bisect.bisect_left)(s.d,d)-1
    def at(s,d,k=0,inc=False):
        i=s.i(d,inc)-k; return s.v[i] if i>=0 else np.nan
    def ma(s,d,n,inc=False):
        i=s.i(d,inc); return s.v[i-n+1:i+1].mean() if i>=n-1 else np.nan
    def pct(s,d,n=252,inc=False):
        i=s.i(d,inc); w=s.v[max(0,i-n+1):i+1]; return (w<=w[-1]).mean() if i>=60 else np.nan
VIX=SR(yh('yahoo_us/y_us_vix.csv')); V3=SR(yh('yahoo_us/y_us_vix3m.csv')); TNX=SR(yh('yahoo_us/y_us_tnx.csv')); MOVE=SR(yh('yahoo_us/y_us_move.csv')); HYG=SR(yh('yahoo_us/y_us_hyg.csv','adjclose'))
LQ=SR(yh('yahoo_us/y_us_lqd.csv','adjclose')); TWD=SR(yh('yahoo_us/y_fx_twd.csv')); DXY=SR(yh('yahoo_us/y_fx_dxy.csv')); SP=SR(yh('yahoo_us/y_us_spx.csv')); SO=SR(yh('yahoo_us/y_us_sox.csv')); OIL=SR(yh('yahoo_us/y_cm_oil.csv'))
UST=SR({r['date']:float(r['2 Yr']) for r in csv.DictReader(open(Wd+'treasury/ust_curve.csv')) if r['2 Yr']}); IRX=SR(yh('yahoo_us/y_us_irx.csv'))
FS={}
for r in csv.DictReader(open(Wd+'fm_spot/fm_spot_inst.csv')):
    if r['name']=='Foreign_Investor': FS[r['date']]=float(r['buy'])-float(r['sell'])
CND={ # 名稱: f(d, 台指序列 T, i)
'VIX>20':lambda d:VIX.at(d)>20,'VIX>25':lambda d:VIX.at(d)>25,'VIX>30':lambda d:VIX.at(d)>30,'VIX<20':lambda d:VIX.at(d)<20,
'VIX>VIX3M（恐慌倒掛）':lambda d:VIX.at(d)>V3.at(d),'VIX 在 20 日均上':lambda d:VIX.at(d)>VIX.ma(d,20),'VIX 5 日升 20%':lambda d:VIX.at(d)/VIX.at(d,5)>1.2,
'10 年債 20 日升 >0.2':lambda d:TNX.at(d)-TNX.at(d,20)>.2,'10 年債 20 日降 >0.2':lambda d:TNX.at(d)-TNX.at(d,20)<-.2,'10 年債在 200 日均上':lambda d:TNX.at(d)>TNX.ma(d,200),'10 年債 60 日升 >0.4':lambda d:TNX.at(d)-TNX.at(d,60)>.4,
'2 年債 60 日升 >0.4':lambda d:UST.at(d)-UST.at(d,60)>.4,'殖利率倒掛(10y<3m)':lambda d:TNX.at(d)<IRX.at(d),'債市波動 MOVE>100':lambda d:MOVE.at(d)>100,'MOVE 在 60 日均上':lambda d:MOVE.at(d)>MOVE.ma(d,60),
'高收益債 HYG<60 日均':lambda d:HYG.at(d)<HYG.ma(d,60),'HYG/LQD<60 日均':lambda d:(HYG.at(d)/LQ.at(d))<np.mean([HYG.at(d,k)/LQ.at(d,k) for k in range(60)]),
'台幣 20 日貶 >1%':lambda d:TWD.at(d)/TWD.at(d,20)>1.01,'美元在 60 日均上':lambda d:DXY.at(d)>DXY.ma(d,60),
'標普<200 日均':lambda d:SP.at(d)<SP.ma(d,200),'標普<50 日均':lambda d:SP.at(d)<SP.ma(d,50),'標普 20 日跌 >5%':lambda d:SP.at(d)/SP.at(d,20)<.95,'費半<200 日均':lambda d:SO.at(d)<SO.ma(d,200),'費半<50 日均':lambda d:SO.at(d)<SO.ma(d,50),'費半 20 日跌 >10%':lambda d:SO.at(d)/SO.at(d,20)<.9}
def mk(bars):
    o=np.array([b['o'] for b in bars]);h=np.array([b['h'] for b in bars]);l=np.array([b['l'] for b in bars]);c=np.array([b['c'] for b in bars]);d=[b['d'] for b in bars]
    cs=np.cumsum(np.r_[0,c]); ma=lambda n:np.array([np.nan if i<n-1 else (cs[i+1]-cs[i+1-n])/n for i in range(len(c))])
    return dict(o=o,h=h,l=l,c=c,d=d,a=np.array([b['atr'] or np.nan for b in bars]),m20=ma(20),m60=ma(60),m200=ma(200),m10=ma(10),n=len(c))
TC={ # 台指本身
'台指<季線':lambda T,i:T['c'][i]<T['m60'][i],'台指>季線':lambda T,i:T['c'][i]>T['m60'][i],'台指<200 日均':lambda T,i:T['c'][i]<T['m200'][i],'台指<月線':lambda T,i:T['c'][i]<T['m20'][i],'放空 2 天已賺錢':lambda T,i:T['c'][i]<T['o'][i-1],'放空 2 天賺 >1ATR':lambda T,i:T['o'][i-1]-T['c'][i]>T['a'][i],'波動大 ATR>1.5%':lambda T,i:T['a'][i]/T['c'][i]>.015}
def path(T,x,mode,nx,zf):
    """x＝放空進場日；從 x+2 開盤起續抱。停損＝max 規則：進場價+2ATR，之後最低+3ATR（只往下移）；nx＝下一筆多單進場日（同開盤回補）。回傳(報酬%,天數)"""
    i0=x+2; e=T['o'][i0]; st=T['o'][x]+2*T['a'][x-1]; ext=min(T['o'][x],T['l'][x:i0].min()); st=min(st,ext+3*T['a'][i0-1])
    lim={'5天':5,'10天':10,'20天':20}.get(mode,60)
    for i in range(i0,T['n']):
        if i>=nx or i-i0>=lim: return (e-T['o'][i])/e*100,i-i0
        if i>i0:   # 昨天收盤的出場條件
            j=i-1
            if mode=='站上月線' and T['c'][j]>T['m20'][j]: return (e-T['o'][i])/e*100,i-i0
            if mode=='站上10日線' and T['c'][j]>T['m10'][j]: return (e-T['o'][i])/e*100,i-i0
            if mode=='外資z≥0' and zf.get(T['d'][j],-9)>=0: return (e-T['o'][i])/e*100,i-i0
        if T['h'][i]>=st:
            p=max(st,T['o'][i]); return (e-p)/e*100,i-i0
        ext=min(ext,T['l'][i]); st=min(st,ext+3*T['a'][i])
    return (e-T['c'][-1])/e*100,T['n']-i0
MODES=['5天','10天','20天','站上10日線','站上月線','外資z≥0','只用移動停損']
