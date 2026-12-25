"""A4 「跳空＋確認」在各國指數／商品自己的主場開盤有沒有？gap＝昨天主場收盤→今天主場開盤；確認＝開盤後 mm 分鐘還在開盤價同一側（同向）；抱到主場收盤前。
同時列「反向」（開盤後走的方向和跳空相反，照開盤後的方向做）。停損不放（先看原始效果）。"""
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/prop')
from fx import *
from c3 import on,twdn
LOC={'SPX500_USD':('America/New_York',930,1600),'NAS100_USD':('America/New_York',930,1600),'US2000_USD':('America/New_York',930,1600),'JP225_USD':('Asia/Tokyo',900,1500),'AU200_AUD':('Australia/Sydney',1000,1600),'UK100_GBP':('Europe/London',800,1630),'FR40_EUR':('Europe/Paris',900,1730),'NL25_EUR':('Europe/Amsterdam',900,1730),
 'XAU_USD':('America/New_York',820,1330),'WTICO_USD':('America/New_York',900,1430),'NATGAS_USD':('America/New_York',900,1430),'USB10Y_USD':('America/New_York',820,1500),'DE10YB_EUR':('Europe/Berlin',800,1715),'UK10YB_GBP':('Europe/London',800,1615),
 'EUR_USD':('Europe/London',800,1700),'GBP_USD':('Europe/London',800,1700),'AUD_USD':('Europe/London',800,1700),'USD_CAD':('America/New_York',800,1500),'CORN_USD':('America/Chicago',930,1315),'SOYBN_USD':('America/Chicago',930,1315),'WHEAT_USD':('America/Chicago',930,1315)}
def ad(hm,m): t=hm//100*60+hm%100+m; return t//60*100+t%60
def sess(k,mms=(15,30,45,60,75,90,120)):
    f=CA+f'sess_{k}.pkl'
    if os.path.exists(f): return pd.read_pickle(f)
    tz,o,c=LOC[k]; X_=fx(k); D=pd.date_range(np.datetime64(int(X_['t'][0]//1440),'D'),np.datetime64(int(X_['t'][-1]//1440),'D'),freq='B'); df=pd.DataFrame(index=D)
    df['o']=pat(X_,tmin(D,ad(o,1),tz),stale=5)            # 開盤後第一分鐘
    for m in mms: df[f'm{m}']=pat(X_,tmin(D,ad(o,m),tz),stale=20)
    for m in (120,60,30): df[f'e{m}']=pat(X_,tmin(D,ad(c,-m),tz),stale=20)
    df['c']=pat(X_,tmin(D,ad(c,-1),tz),stale=20)
    a=np.searchsorted(X_['t'],tmin(D,o,tz)); b=np.searchsorted(X_['t'],tmin(D,c,tz)); hi=np.full(len(D),np.nan); lo=hi.copy()
    for i,(x,y) in enumerate(zip(a,b)):
        if y-x>60: hi[i]=X_['h'][x:y].max(); lo[i]=X_['l'][x:y].min()
    df['hi'],df['lo']=hi,lo; df=df[np.isfinite(hi)&np.isfinite(df.c)&np.isfinite(df.o)].copy(); pc=df.c.shift(1); gapd=(pd.Series(df.index,index=df.index).diff().dt.days<=5); df['pc']=pc.where(gapd)
    tr=np.maximum(df.hi,df.pc)-np.minimum(df.lo,df.pc); df['atr']=tr.rolling(20,min_periods=15).mean().shift(1); df['dn']=(df.c<df.c.rolling(60).mean()).shift(1).fillna(False); df['tw']=on(df.index,twdn).shift(1); df.to_pickle(f); return df
def gc(df,th=.2,mm=30,cost=.00015,end='c',th2=0.):
    A=df.atr.values; g=((df.o-df.pc)/A).values; q=((df[f'm{mm}']-df.o)/A).values; y=((df[end]-df[f'm{mm}'])/A).values-0; s=np.where(abs(q)>th2,np.sign(q),0); ok=np.isfinite(g)&np.isfinite(q)&np.isfinite(y)&(abs(g)>th)&(s!=0)&(abs(g)<8); c_=cost*df[f'm{mm}'].values/A
    return ok,s*y-c_,np.sign(g)*s>0
if __name__=='__main__':
    H=[]
    for k in LOC:
        df=sess(k); dn=df.dn.values.astype(bool); tw=df.tw.values==1; 
        for th in (.2,):
            for mm in (30,75):
                ok,x,same=gc(df,th,mm); f=lambda m:'n%4d %+.3f t%5.2f'%(m.sum(),x[m].mean(),tstat(x[m])) if m.sum()>10 else 'n%d'%m.sum()
                print(k.ljust(11),str(df.index[0])[:4],f'gap>{th} {mm}分','同向',f(ok&same),'｜反向',f(ok&~same),'｜自己季線下 同',f(ok&same&dn),'反',f(ok&~same&dn),'｜台股季線下 同',f(ok&same&tw),'反',f(ok&~same&tw)); H.append((k,mm,x[ok&same].mean(),tstat(x[ok&same]),x[ok&~same].mean(),tstat(x[ok&~same]),x[ok&same&dn].mean(),x[ok&same&tw].mean()))
    H=pd.DataFrame(H,columns=['k','mm','same','t','opp','t_o','same_dn','same_tw']); eq=H.k.isin(list(LOC)[:8]); print(H[eq].groupby('mm').mean(numeric_only=True).round(3)); print(H[~eq].groupby('mm').mean(numeric_only=True).round(3))
