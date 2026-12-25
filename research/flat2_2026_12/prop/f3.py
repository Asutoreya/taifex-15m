"""F3 VIX 高點回落之後（自己的指數還在 60 日線下）抱多：加權 1997～2015（樣本外）、日韓港中、標普、那斯達克、EWT；和『還沒回落』比。"""
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/prop')
from lib import *
W=S+'world/'
def rd(p):
    x=pd.read_csv(p); x.columns=[c.lower() for c in x.columns]; dc=[c for c in x.columns if 'date' in c][0]; x[dc]=pd.to_datetime(x[dc]); s=x.drop_duplicates(dc).set_index(dc); return pd.to_numeric(s['adjclose'] if 'adjclose' in s else s['close'],errors='coerce').dropna()
v=rd(W+'yahoo_us/y_us_vix.csv'); 
F_={'加權':('yahoo_tw/y_twii.csv',1),'日經':('yahoo_us/y_as_n225.csv',1),'韓國':('yahoo_us/y_as_ks11.csv',1),'香港':('yahoo_us/y_as_hsi.csv',1),'上海':('yahoo_us/y_as_sse.csv',1),'標普':('yahoo_us/y_us_spx.csv',0),'那斯達克':('yahoo_us/y_us_ixic.csv',0),'EWT':('yahoo_us/y_us_ewt.csv',0)}
f=lambda x:'%4d天 %+.3f%%/日 t%4.1f 夏%+.2f'%(len(x),x.mean(),tstat(x.values),x.mean()/x.std()*252**.5) if len(x)>5 else '%d天'%len(x)
R={}
for k,(p,asia) in F_.items():
    c=rd(W+p); c=c[c.index>='1990-01-01']; r=c.pct_change()*100; vv=v.reindex(v.index.union(c.index)).ffill(); V=vv.shift(1).reindex(c.index) if asia else vv.reindex(c.index); y=r.shift(-1); 
    if asia: y=(c.shift(-2)/c.shift(-1)-1)*100       # 亞洲：隔天收盤才進（保守，等於延一天）
    dn=c<c.rolling(60).mean(); hi=V.rolling(20).max(); print('==',k,c.index[0].date(),'季線下平均',f(y[dn].dropna()))
    for H in (25,30,35):
        for x in (.7,.8,.9):
            q=dn&(hi>=H)&(V<=hi*x); n=dn&(hi>=H)&(V>hi*x); R[(k,H,x)]=(y[q&(c.index<'2015-06-15')].mean()-y[n&(c.index<'2015-06-15')].mean(),y[q&(c.index<'2015-06-15')].mean()); print(f'  高點≥{H} 回落≤{x}',f(y[q].dropna()),'｜2015/6 前',f(y[q&(c.index<'2015-06-15')].dropna()),'｜沒回落',f(y[n].dropna()),'｜2015/6 前沒回落',f(y[n&(c.index<'2015-06-15')].dropna()))
z=pd.DataFrame(R,index=['差','回落平均']).T; print(z['差'].unstack(0).round(2)); print('2015/6 以前 回落後日均 中位 %+.3f%%，正的比例 %.0f%%；比沒回落好的比例 %.0f%%'%(z['回落平均'].median(),(z['回落平均']>0).mean()*100,(z['差']>0).mean()*100))
