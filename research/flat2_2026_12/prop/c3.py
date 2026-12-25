"""C3 美股三個指數 2005～2020：開盤前走勢 → 開盤後的相關與逆勢損益；依台股季線上／下、自己季線上／下。紐約時間。"""
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/prop')
from fx import *
tw=pd.read_csv('/home/user/taifex-15m/data/research/twii_1d.csv'); tw.columns=[c.lower() for c in tw.columns]; dcol=[c for c in tw.columns if 'date' in c or 'time' in c][0]; tw=tw[pd.to_numeric(tw.close,errors='coerce')>0]; twc=pd.Series(pd.to_numeric(tw.close).values,index=pd.to_datetime(tw[dcol].astype(str).str[:10])); twdn=(twc<twc.rolling(60).mean()).astype(float)
def on(ix,s): return s.reindex(s.index.union(ix)).ffill().reindex(ix)
NY='America/New_York'; T=dict(p16=(1600,-1),p18=(1800,-1),e2=(200,0),e4=(400,0),o=(930,0),a10=(1000,0),a11=(1100,0),a12=(1200,0),a14=(1400,0),a15=(1500,0),a1530=(1530,0),c=(1559,0))
def panel(k,tz=NY,T=T,cal=None):
    X_=fx(k); d0=X_['t'][0]//1440; d1=X_['t'][-1]//1440; D=pd.date_range(np.datetime64(int(d0),'D'),np.datetime64(int(d1),'D'),freq='B'); df=pd.DataFrame(index=D)
    prev=pd.DatetimeIndex([x-pd.Timedelta(days=3 if x.weekday()==0 else 1) for x in D])
    for a,(hm,off) in T.items(): df[a]=pat(X_,tmin(prev if off==-1 else D,hm,tz),stale=20)
    # 日 ATR：用當天 9:30～16:00 的高低加上前收
    return df
def addatr(df,k,tz=NY,o=930,c=1600):
    X_=fx(k); a=np.searchsorted(X_['t'],tmin(df.index,o,tz)); b=np.searchsorted(X_['t'],tmin(df.index,c,tz)); hi=np.full(len(df),np.nan); lo=hi.copy()
    for i,(x,y) in enumerate(zip(a,b)):
        if y-x>60: hi[i]=X_['h'][x:y].max(); lo[i]=X_['l'][x:y].min()
    df['hi'],df['lo']=hi,lo; df=df[np.isfinite(hi)].copy(); pc=df.c.shift(1); tr=np.maximum(df.hi,pc)-np.minimum(df.lo,pc); df['atr']=tr.rolling(20,min_periods=15).mean().shift(1); df['own_dn']=(df.c<df.c.rolling(60).mean()).shift(1).fillna(False); return df
if __name__=='__main__':
    for k in ('SPX500_USD','NAS100_USD','US2000_USD'):
        df=addatr(panel(k),k); dn=on(df.index,twdn).shift(1).values==1; own=df.own_dn.values.astype(bool); A=df.atr
        print(k,len(df),df.index[0].date(),df.index[-1].date())
        pre={'16→930':(df.o-df.p16)/A,'16→2':(df.e2-df.p16)/A,'2→930':(df.o-df.e2)/A,'4→930':(df.o-df.e4)/A}; post={'30分':(df.a10-df.o)/A,'90分':(df.a11-df.o)/A,'150分':(df.a12-df.o)/A,'到收盤':(df.c-df.o)/A}
        for a,x in pre.items():
            o=[]
            for b,y in post.items():
                r=[]
                for m in (np.ones(len(df),bool),dn,own,~own): q=m&np.isfinite(x)&np.isfinite(y); r.append('%.1f'%(np.corrcoef(np.clip(x[q],-3,3),np.clip(y[q],-3,3))[0,1]*q.sum()**.5))
                o.append(b+' '+'/'.join(r))
            print('  相關t 全部/台股季線下/自己季線下/自己季線上',a,'｜'.join(o))
        x=pre['16→930']
        for th in (.2,.5): 
            s=-np.sign(x)*(abs(x)>th); print('   逆勢 >%.1f'%th,'｜'.join(b+' 全 n%d %+.3f t%.1f 台下 %+.3f t%.1f 自下 %+.3f t%.1f'%((s!=0).sum(),(s*y)[s!=0].mean(),tstat((s*y)[s!=0].values),(s*y)[(s!=0)&dn].mean(),tstat((s*y)[(s!=0)&dn].values),(s*y)[(s!=0)&own].mean(),tstat((s*y)[(s!=0)&own].values)) for b,y in post.items()))
