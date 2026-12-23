"""訊號日收盤就知道的「行情差」候選。每個回傳 {日期: True＝差}。日期＝台股日期；美股、VIX、油價用這天以前最後一個收盤。"""
from base import *
import pandas as pd
def ser(bars): i=[b['d'] for b in bars]; return pd.Series([b['c'] for b in bars],i),pd.Series([b['h'] for b in bars],i),pd.Series([b['l'] for b in bars],i),pd.Series([b['atr'] or np.nan for b in bars],i)
def usl(rows,days):
    """美股序列 → 對齊到台股日期（嚴格早於那天）。"""
    s=pd.Series({d:(v[3] if isinstance(v,(list,tuple)) else v) for d,v in rows.items()}).sort_index(); k=np.searchsorted(s.index.values,np.array(days))-1; return lambda f:pd.Series(np.where(k>=0,f(s).values[np.maximum(k,0)],np.nan),days)
def hyst(on,off):
    """on 成立＝開始差，off 成立＝恢復正常。"""
    st_=False; out=[]
    for a,b in zip(on.values,off.values):
        if not st_ and a: st_=True
        elif st_ and b: st_=False
        out.append(st_)
    return pd.Series(out,on.index)
def market(bars,spx,sox,vix):
    c,h,l,a=ser(bars); D=list(c.index); ma=lambda n:c.rolling(n).mean(); X=usl(spx,D); Y=usl(sox,D); V=usl(vix,D); vx=V(lambda s:s); o={}
    for n in(60,120,200,240): o[f'台指在 {n} 日線下']=c<ma(n)
    o['季線在 200 日線下']=ma(60)<ma(200); o['200 日線往下（20 天）']=ma(200)<ma(200).shift(20)
    for n in(60,120,250): o[f'台指 {n} 天報酬 <0']=c<c.shift(n)
    for q in(.1,.15,.2): o[f'台指離一年高點 {q:.0%} 以上']=c<c.rolling(250,min_periods=120).max()*(1-q)
    o['標普在 200 日線下']=X(lambda s:(s<s.rolling(200).mean()).astype(float))>0; o['費半在 200 日線下']=Y(lambda s:(s<s.rolling(200).mean()).astype(float))>0
    o['標普、台指都在 200 日線下']=o['標普在 200 日線下']&o['台指在 200 日線下']
    for q in(20,25,30): o[f'VIX ≥{q}']=vx>=q
    for q in(2,2.5,3): o[f'台指 ATR ≥{q}%']=a/c*100>=q
    o['跌破 200 日線 3% 開始、站回 3% 恢復']=hyst(c<ma(200)*.97,c>ma(200)*1.03)
    er=(c-c.shift(60)).abs()/c.diff().abs().rolling(60).sum(); o['盤整（60 天效率 <0.1）']=er<.1
    return {k:v.fillna(False).to_dict() for k,v in o.items()}
MK=market(T2,SPX,SOX,VIX); MKL=market(TXS,SPX,SOXA,VIX)
def dd_switch(x,q,back,k8='r8'):
    """帳戶從高點回檔 ≥q 之後進場的單用 8 折；回到離高點 back 以內恢復。"""
    e=pk=1.; bad=False; cur=None; use=False; out=[]
    for i,s in enumerate(x['h']):
        if s!=cur: cur=s; use=bad and s is not None
        r=x[k8][i] if use else x['r10'][i]; e*=1+r; pk=max(pk,e); d=e/pk-1
        if d<=-q: bad=True
        elif d>=-back: bad=False
        out.append(r)
    return np.array(out)
def own(x,n,th=0.):
    """自己的規則淨值近 n 天報酬 <th → 差（用現在倍數那條算）。"""
    c=np.r_[0,np.cumsum(x['r10'])]; return {d:(c[i+1]-c[max(0,i+1-n)])<th for i,d in enumerate(x['d'])}
def env_state(env,ds,n,lo=0.,hi=0.):
    """環境（假訊號平均）近 n 天報酬 <lo 開始差、>hi 恢復。"""
    s=pd.Series(env,ds).rolling(n,min_periods=min(n,60)).sum(); return hyst(s<lo,s>hi).to_dict()
