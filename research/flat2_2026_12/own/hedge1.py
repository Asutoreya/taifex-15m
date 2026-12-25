"""避險三腳（黃金、美元、美國 10 年債殖利率，各自在 MA 上才抱）：長期、台股季線下、實際空手日的表現；鄰近參數；只在空手時加大。"""
import numpy as np,pandas as pd,itertools,sys
W='/tmp/claude-0/s/639170154110/scratchpad/world/'; L='/home/user/taifex-15m/data/'
def rd(f,live=None):
    x=pd.read_csv(W+f,parse_dates=['date']).set_index('date').close.dropna()
    if live: y=pd.read_csv(L+live,parse_dates=['time']).set_index('time').close.dropna(); x=pd.concat([x[x.index<y.index[0]],y]) if y.index[0]<=x.index[-1] else x
    return x[~x.index.duplicated()]
gc=rd('yahoo_us/y_cm_gold.csv'); g=rd('yahoo_us/y_us_gld.csv','gld_1d.csv'); r0=gc.pct_change()[:'2004-11-18']
G=pd.concat([r0,g.pct_change().dropna()]); G=G[~G.index.duplicated()].dropna(); GP=(1+G).cumprod()
X=rd('yahoo_us/y_fx_dxy.csv','dxy_1d.csv')['1998':]; T=rd('yahoo_us/y_us_tnx.csv','tnx_1d.csv')['1998':]
tw=pd.read_csv(W+'yahoo_tw/y_twii.csv',parse_dates=['date']).set_index('date').close.dropna(); live=pd.read_csv(L+'twii_1d.csv',parse_dates=['time']).set_index('time').close; tw=pd.concat([tw[tw.index<live.index[0]],live]); tw=tw[~tw.index.duplicated()]
st=pd.read_csv('/tmp/claude-0/s/639170154110/scratchpad/w/pack/state.csv',parse_dates=['date']).set_index('date')
def leg(c,inv,N=100,span=40,tv=.10,cap=3.,cost=1e-4,typ='ma'):
    ch=c.diff() if inv else c.pct_change(); sd=ch.ewm(span=span,min_periods=30).std()
    if typ=='ma': on=(c<c.rolling(N).mean()) if inv else (c>c.rolling(N).mean())
    elif typ=='mom': on=(c<c.shift(N)) if inv else (c>c.shift(N))
    w=tv/3**.5/(sd*252**.5); w=w if inv else w.clip(upper=cap); p=(on*w).shift(1); r=p*(-ch if inv else ch)-p.diff().abs().fillna(0)*(.005 if inv else cost); return r
def sleeve(N=100,span=40,tv=.10,typ='ma',which='gxt'):
    R=[]
    if 'g' in which: R.append(leg(GP,False,N,span,tv,cost=2e-4,typ=typ))
    if 'x' in which: R.append(leg(X,False,N,span,tv,cost=1e-4,typ=typ))
    if 't' in which: R.append(leg(T,True,N,span,tv,typ=typ))
    return pd.concat(R,axis=1).fillna(0)
def s(r): v=(1+r).cumprod(); return f'{len(r):5d}天 年化{(v.iloc[-1]**(252/len(r))-1)*100:5.1f}% 夏普{r.mean()/r.std()*252**.5:5.2f} 回檔{(v/v.cummax()-1).min()*100:6.1f}%' if len(r)>5 else '-'
below=(tw<tw.rolling(60).mean()).shift(1)
if __name__=='__main__':
    D=sleeve()['2001':]; r=D.sum(axis=1); b=below.reindex(r.index,method='ffill').fillna(False).astype(bool); f=(st.state=='flat').reindex(r.index).fillna(False).astype(bool)
    print('全部 2001～',s(r)); print('台股季線下 2001～',s(r[b])); print('季線下 2001～2015/6',s(r[b&(r.index<'2015-06-15')])); print('實際空手 2015/6～2026/12',s(r[f])); print('  其中 2015～2018/8',s(r[f&(r.index<'2018-08-09')]),' 2018/8～',s(r[f&(r.index>='2018-08-09')]))
    for i,n in enumerate(('黃金','美元','美債')): q=D.iloc[:,i]; print(n,'全部',s(q),'｜季線下',s(q[b]),'｜空手',s(q[f]))
    print('逐年', {int(y):round(((1+v).prod()-1)*100,1) for y,v in r.groupby(r.index.year)})
    out=[]
    for typ,N,span in itertools.product(('ma','mom'),(40,60,80,100,120,150,200,250),(20,40,60)):
        r=sleeve(N,span,typ=typ)['2001':].sum(axis=1); sh=lambda q:q.mean()/q.std()*252**.5; out.append((typ,N,span,round(sh(r),2),round(sh(r[b]),2),round(sh(r[b&(r.index<'2015-06-15')]),2),round(sh(r[f]),2)))
    d=pd.DataFrame(out,columns=['typ','N','span','全部','季線下','季線下<2015','空手']); print(d.groupby(['typ','N'])[['全部','季線下','季線下<2015','空手']].mean().round(2).to_string()); print('中位',d.iloc[:,3:].median().to_dict())
