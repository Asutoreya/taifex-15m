"""組出標的報酬面板（全部是『超額報酬』：扣掉資金成本，等於期貨的損益），存成 pickle。"""
from lib import *
rf=(yh('yahoo_us/y_us_irx.csv').close/100)
def rfd(ix): return rf.reindex(ix,method='ffill').shift(1).fillna(0)/252
def shift_fix(f):
    """Yahoo 期貨日K 夏令時間日期早標一天：逐日用 ETF／現貨核對後往後移一個美股日。"""
    x=yh(f); return x
spx=yh('yahoo_us/y_us_spx.csv'); D=spx.index
P={}; O={}     # P：每天超額報酬；O：OHLC（有的話，用來算開盤進出）
def add(n,x,div=0.,fund=True):
    c=x.close; r=c.pct_change()+div/252
    if fund: r=r-rfd(c.index)
    P[n]=r; O[n]=x
add('SPX',spx,.018); add('IXIC',yh('yahoo_us/y_us_ixic.csv'),.008); add('SOX',yh('yahoo_us/y_us_sox.csv'),.010)
for n,f in dict(GLD='gld',TLT='tlt',IEF='ief',SHY='shy',HYG='hyg',LQD='lqd',EEM='eem',XLU='xlu',XLP='xlp',USMV='usmv',SMH='smh',EWT='ewt',SPY='spy').items(): add(n,yh(f'yahoo_us/y_us_{f}.csv',adj=True))
for n,f in dict(N225='y_as_n225',KS11='y_as_ks11',HSI='y_as_hsi',SSE='y_as_sse').items(): add(n,yh(f'yahoo_us/{f}.csv'),.02)
for n,f in dict(DXY='y_fx_dxy',TWD='y_fx_twd',JPY='y_fx_jpy',KRW='y_fx_krw',CNY='y_fx_cny').items(): add(n,yh(f'yahoo_us/{f}.csv'),fund=False)
for n in ['GOLD','SILVER','PLAT','PALLAD','COPPER','CRUDE_W','GAS_US','HEATOIL','CORN','WHEAT','SOYBEAN','SOYMEAL','SOYOIL','SUGAR11','COFFEE','COCOA','COTTON','LIVECOW','LEANHOG','NASDAQ','SP500','DOW','RUSSELL','DAX','CAC','EUROSTX','FTSE100','NIKKEI','HANG','KOSPI','US2','US5','US10','US20','US30','BUND','BOBL','BTP','OAT','GILT','JGB','EUR','GBP','JPYf','AUD','CAD','CHF','NZD','MXP','DX','VIX','V2X','BITCOIN','FTSETAIWAN','US-TECH','SGX','SPI200','BRENT-LAST','FTSECHINAA']:
    src='JPY' if n=='JPYf' else n
    try: x=ps_adj(src)
    except Exception as e: print('no',n,e); continue
    P['f_'+n]=x.r; O['f_'+n]=x
pd.to_pickle((P,O,rf),'/home/claude/work/lab/panel.pkl')
for k,v in P.items(): v=v.dropna(); print(k,len(v),v.index[0].date(),v.index[-1].date(),'年化%.1f%% 波動%.1f%% 最大單日%.1f/%.1f'%(v.mean()*25200,v.std()*252**.5*100,v.min()*100,v.max()*100))
