"""跨時區順勢籃子：8 個外國指數現貨時段，兩種進場（A 跳空＋確認：開盤離昨收 > th，m0 分鐘後還在開盤同一側 → 順勢；B 開盤後 m0 分走超過 th → 順勢），停損 0.75 ATR、收盤前 5 分出。ATR 單位、扣 0.02%。
比：台股季線下／上、實際完全空手（2015/6～2020/5）、台指自己的早盤單同一天一起做時的相關。"""
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/w')
from px import *; from hedge1 import below,tw
NM={'JP225_USD':'日經','AU200_AUD':'澳洲','FR40_EUR':'法國','NL25_EUR':'荷蘭','UK100_GBP':'英國','SPX500_USD':'標普','NAS100_USD':'那指','US2000_USD':'羅素'}
flat_=pd.Series(FLAT,index=pd.to_datetime(DATES)); bl=below.astype(float)
def load(x):
    z=np.load(S+'w/fx/'+x+'.npz'); d=pd.to_datetime(z['dates'].astype('U10')); O,H,L,C=(z[k].astype(float) for k in 'ohlc'); O=np.where(np.isnan(O),C,O); n=O.shape[1]
    op=np.array([r[np.isfinite(r)][0] if np.isfinite(r).any() else np.nan for r in C]); first=np.array([np.flatnonzero(np.isfinite(r))[0] for r in C]); c=C[:,-1]; hi=np.nanmax(H,1); lo=np.nanmin(L,1); o0=O[np.arange(len(d)),first]; pc=lag(c); tr=np.maximum(hi-lo,np.maximum(abs(hi-pc),abs(lo-pc))); atr=lag(pd.Series(tr).rolling(20).mean().values); own=lag(c)<lag(pd.Series(c).rolling(60).mean().values)
    H=np.where(np.isnan(H),C,H); L=np.where(np.isnan(L),C,L); return d,O,H,L,C,o0,first,pc,atr,own,n
def run(Q,mode,m0,th,sl=.75,tp=0.,cost=.0002):
    d,O,H,L,C,o0,first,pc,atr,own,n=Q; ok=np.isfinite(pc)&np.isfinite(atr)&(first<=5); p=C[:,m0-1]
    if mode=='A': g_=(o0-pc)/atr; s=np.where((abs(g_)>th)&(np.sign(p-o0)==np.sign(g_)),np.sign(g_),0)
    else: g_=(p-o0)/atr; s=np.where(abs(g_)>th,np.sign(g_),0)
    r=np.flatnonzero(ok&(s!=0)&np.isfinite(O[:,m0])); R=walk(O,H,L,C,r,np.full(len(r),m0),np.full(len(r),n-6),s[r].astype(np.int64),sl*atr[r],tp*atr[r]); x=R[:,0]/atr[r]-cost*O[r,m0]/atr[r]; return pd.Series(x,index=d[r]),pd.Series(s[r],index=d[r])
if __name__=='__main__':
    QS={k:load(k) for k in NM}; tb=lambda ix:bl.reindex(ix,method='ffill').fillna(0).values==1; fl=lambda ix:flat_.reindex(ix).fillna(False).values.astype(bool)
    f=lambda x:'%4d %+.3f t%4.1f'%(len(x),x.mean(),tstat(x.values)) if len(x)>5 else '   -'
    for mode,m0,th in (('A',75,.2),('A',60,.2),('A',30,.2),('B',30,.15),('B',60,.2),('B',75,.25)):
        print('==',mode,m0,th); al=[]
        for k,Q in QS.items():
            x,s=run(Q,mode,m0,th); al.append(x.rename(k)); a=x.values*0; own=pd.Series(Q[9],index=Q[0]).reindex(x.index).values
            print(NM[k],'全',f(x),'｜台股季線下',f(x[tb(x.index)]),'｜季線上',f(x[~tb(x.index)]),'｜自己季線下',f(x[own]),'｜完全空手',f(x[fl(x.index)]))
        D=pd.concat(al,axis=1); g=D.mean(axis=1); print('  以天為單位平均 台股季線下 %+.3f t%.1f｜季線上 %+.3f t%.1f｜空手 %+.3f t%.1f (n=%d)'%tuple(v for q in (g[tb(g.index)],g[~tb(g.index)]) for v in (q.mean(),tstat(q.values))).__add__(()) if False else '  以天為單位平均 台股季線下 %s｜季線上 %s｜空手 %s'%(f(g[tb(g.index)]),f(g[~tb(g.index)]),f(g[fl(g.index)])))
