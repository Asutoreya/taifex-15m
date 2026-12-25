"""管理期貨（趨勢＋利差）在台股弱的時候表現如何：pysystemtrade 期貨面板，參數用公開的預設值（EWMAC 16/64、32/128、64/256；carry 年化/波動），不挑。"""
import pandas as pd,numpy as np,warnings,os; warnings.filterwarnings('ignore')
PS='/home/user/robcarver17/pysystemtrade/data/futures/'; WD='/tmp/claude-0/s/639170154110/scratchpad/world/'; PK='/tmp/claude-0/s/639170154110/scratchpad/w/pack/'
G=dict(EQ=['SP500','NASDAQ','DAX','CAC','FTSE100','NIKKEI','HANG','KOSPI','AEX','SMI','MSCISING','RUSSELL','FTSECHINAA','OMX','IBEX'],RT=['US2','US5','US10','US20','US30','BUND','BOBL','SHATZ','OAT','BTP','JGB','GILT','KR3','KR10','CAD10'],FX=['EUR','GBP','JPY','AUD','CAD','CHF','NZD','MXP','SEK','NOK','BRE','RUR','INR','CNH'],MT=['GOLD','SILVER','PLAT','PALLAD','COPPER','IRON'],EN=['CRUDE_W','BRENT-LAST','GAS_US','HEATOIL','GASOILINE','GASOIL'],AG=['CORN','WHEAT','SOYBEAN','SOYMEAL','SOYOIL','SUGAR11','COFFEE','COCOA','COTTON','LIVECOW','LEANHOG','REDWHEAT','RICE'],VOL=['VIX','V2X'])
def one(n):
    m=pd.read_csv(PS+f'multiple_prices_csv/{n}.csv',index_col=0,parse_dates=True); a=pd.read_csv(PS+f'adjusted_prices_csv/{n}.csv',index_col=0,parse_dates=True).iloc[:,0]
    a=a.groupby(a.index.normalize()).last().dropna(); m=m.groupby(m.index.normalize()).last().reindex(a.index); p=m.PRICE.ffill(); d=a.diff(); sd=d.ewm(35,min_periods=20).std(); lo=sd.rolling(500,min_periods=50).quantile(.05); sd=np.maximum(sd,lo)
    r=d/p.shift(1)
    f=[]
    for k,s in ((16,4.1),(32,2.79),(64,1.91)): x=(a.ewm(span=k,min_periods=k).mean()-a.ewm(span=4*k,min_periods=k).mean())/sd*s; f.append(x.clip(-20,20))
    tr=pd.concat(f,axis=1).mean(axis=1)*1.15
    q=m.dropna(subset=['PRICE','CARRY']); 
    def ym(c): c=pd.to_numeric(c,errors='coerce'); y=(c//10000); mm=(c//100)%100; return y+mm/12
    yrs=(ym(q.CARRY_CONTRACT)-ym(q.PRICE_CONTRACT)); roll=(q.PRICE-q.CARRY)/yrs.replace(0,np.nan); ca=(roll.reindex(a.index).ffill(limit=10)/(sd*16)); ca=ca.ewm(90,min_periods=10).mean()*30
    ca=ca.clip(-20,20); z=d/sd.shift(1)     # 每單位風險的報酬
    return pd.DataFrame({'z':z.clip(-15,15),'tr':tr.shift(1)/10,'ca':ca.shift(1)/10,'r':r})
Z={}
for g,L in G.items():
    for n in L:
        try: Z[(g,n)]=one(n)
        except Exception as e: print('no',n,repr(e)[:60])
def port(kind,groups=None,long=False):
    out={}
    for (g,n),x in Z.items():
        if groups and g not in groups: continue
        w={'tr':x.tr,'ca':x.ca,'both':.5*(x.tr+x.ca),'long':pd.Series(1.,x.index)}[kind]; out[(g,n)]=(w*x.z).where(w.notna())
    D=pd.DataFrame(out); gs=D.T.groupby(level=0).mean().T; p=gs.mean(axis=1); p=p[p.index>='1990']; v=p.ewm(60,min_periods=40).std().shift(1); return (p/v*(.10/252**.5)).clip(-.05,.05).dropna()      # 年化波動 10%
twii=pd.read_csv(WD+'yahoo_tw/y_twii.csv',index_col=0,parse_dates=True).iloc[:,3]; twii.name='c'
tw=pd.read_csv(WD+'yahoo_tw/y_twii.csv',index_col=0,parse_dates=True); tw.columns=[c.lower() for c in tw.columns]; twii=tw['close'].dropna()
st=pd.read_csv(PK+'state.csv',parse_dates=['date']).set_index('date'); fl=((st.state=='flat')&(st.busy==0)).astype(float)
def on(s,ix): return s.reindex(ix.union(s.index)).ffill().reindex(ix)
def rep(nm,p):
    ix=p.index; px=on((twii<twii.rolling(60).mean()).shift(1).astype(float),ix); f=on(fl,ix)
    def s(m): z=p[m]; v=(1+z).cumprod(); return 'n%5d 年%6.1f%% 夏普%5.2f 回檔%6.1f%%'%(len(z),z.mean()*25200,z.mean()/z.std()*252**.5,((v/v.cummax()).min()-1)*100)
    a=(ix>='1998')&(ix<'2015-06-15'); b=(ix>='2015-06-15')
    print('%-16s 98-15 全部 %s｜98-15 台股季線下 %s｜15/6-24/3 全部 %s｜空手日 %s'%(nm,s(a),s(a&(px==1)),s(b),s(b&(f==1))))
P={}
for k in ('tr','ca','both','long'):
    P[k]=port(k); rep('全部 '+k,P[k])
for g in G: rep(g+' 趨勢',port('tr',[g])); rep(g+' 利差',port('ca',[g]))
pd.to_pickle(P,'/tmp/claude-0/s/639170154110/scratchpad/w/cta.pkl')
