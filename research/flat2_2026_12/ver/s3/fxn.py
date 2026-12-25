"""外國指數 1 分K（2005～2020/5，全天）：重做『收盤→美股開盤』(G) 和『美股開盤後 n 分』(Q) 的夜盤動能。
兩種時間表：clk＝和台指一樣的台北時鐘（C＝05:45 UTC、出場＝00:45 UTC）；own＝自己的現貨收盤→美股開盤→自己的隔天現貨開盤。
輸出 s3/fxn_指數.npz：D, G_clk, G_own, Q[n], R[表, 進場分, 方向, 停損], A, gapdays[表]"""
import sys,glob,csv,numpy as np,pandas as pd,datetime as dt
from zoneinfo import ZoneInfo
from multiprocessing import Pool
from numba import njit
sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/ver/s2')
S='/tmp/claude-0/s/639170154110/scratchpad/'; D_='/home/user/futuresharks/financial-data/pyfinancialdata/data/currencies/oanda/'
IX={'AU200_AUD':('Australia/Sydney',600,960),'JP225_USD':('Asia/Tokyo',540,900),'FR40_EUR':('Europe/Paris',540,1050),'NL25_EUR':('Europe/Amsterdam',540,1050),'UK100_GBP':('Europe/London',480,990),
    'SPX500_USD':('America/New_York',570,960),'NAS100_USD':('America/New_York',570,960),'US2000_USD':('America/New_York',570,960)}
QM=[5,10,15,20,30,45,60,75,90]; SL=[.5,.75,1.0,99.]; COST=.0002
@njit(cache=False)
def scan(o,h,l,a,b,e,A,x,sl,cost,out):
    for si in range(2):
        s=1. if si==0 else -1.
        for q in range(len(sl)):
            p=e-s*sl[q]*A; r=np.nan
            if sl[q]<50:
                for i in range(a,b):
                    if i>a and (o[i]-p)*s<=0: r=o[i]; break
                    lo=l[i] if s>0 else h[i]
                    if (lo-p)*s<=0: r=p; break
            if np.isnan(r): r=x
            out[si,q]=((r/e-1)*s-cost)*e/A
def utc(d,mi,tz): return int(dt.datetime(d.year,d.month,d.day,mi//60,mi%60,tzinfo=ZoneInfo(tz)).timestamp())//60
def one(k):
    tz,oa,cb=IX[k]; X=[]
    for f in sorted(glob.glob(D_+k+'/*/*.csv')): X.append(pd.read_csv(f,usecols=['time','open','high','low','close'],dtype={'open':'f4','high':'f4','low':'f4','close':'f4'}))
    x=pd.concat(X); t=pd.to_datetime(x['time'],format='%Y-%m-%d %H:%M:%S').values.astype('datetime64[m]').astype('int64'); od=np.argsort(t,kind='stable'); t=t[od]; o,h,l,c=(x[n].values[od].astype(float) for n in('open','high','low','close')); del x,X
    keep=np.r_[True,np.diff(t)>0]; t,o,h,l,c=t[keep],o[keep],h[keep],l[keep],c[keep]
    # 自己的現貨日K → ATR20
    d0=dt.datetime.utcfromtimestamp(t[0]*60).date(); d1=dt.datetime.utcfromtimestamp(t[-1]*60).date(); days=[d0+dt.timedelta(days=i) for i in range((d1-d0).days+1)]; days=[d for d in days if d.weekday()<5]
    B=[]
    for d in days:
        a,b=np.searchsorted(t,[utc(d,oa,tz),utc(d,cb,tz)])
        if b-a<.3*(cb-oa): continue
        B.append((d,o[a],h[a:b].max(),l[a:b].min(),c[b-1],utc(d,cb,tz)))
    bd=[b[0] for b in B]; bc=np.array([b[5] for b in B]); H_,L_,C_=(np.array([b[j] for b in B]) for j in(2,3,4)); tr=np.r_[np.nan,np.maximum(H_[1:]-L_[1:],np.maximum(abs(H_[1:]-C_[:-1]),abs(L_[1:]-C_[:-1])))]
    atr=np.full(len(B),np.nan)
    for i in range(20,len(B)): atr[i]=tr[i-19:i+1].mean()
    ma=np.full(len(B),np.nan)
    for i in range(59,len(B)): ma[i]=C_[i-59:i+1].mean()
    us=sorted((r.get('date') or r.get('time')) for r in csv.DictReader(open(S+'world/yahoo_us/y_us_spx.csv'))); us=[dt.date.fromisoformat(u) for u in us if str(d0)<=u<=str(d1)]
    openset=set(bd); out=[]; slv=np.array(SL)
    for D in us:
        T0=utc(D,570,'America/New_York'); a=np.searchsorted(t,T0)
        if a>=len(t) or t[a]>T0+5: continue
        j=np.searchsorted(bc,T0,side='right')-1            # 美股開盤前最後一個自己的現貨收盤
        if j<60 or not np.isfinite(atr[j]) or T0-bc[j]>5*1440: continue
        A=atr[j]; p0=o[a]
        tc=int(dt.datetime(D.year,D.month,D.day,5,45,tzinfo=dt.timezone.utc).timestamp())//60; ic=np.searchsorted(t,tc)-1; Cc=c[ic] if ic>=0 and tc-t[ic]<=60 else np.nan
        # 出場時間
        nd=D+dt.timedelta(days=1)
        while nd.weekday()>=5: nd+=dt.timedelta(days=1)
        xc=int(dt.datetime(nd.year,nd.month,nd.day,0,45,tzinfo=dt.timezone.utc).timestamp())//60
        jn=j+1
        while jn<len(B) and utc(B[jn][0],oa,tz)<=T0: jn+=1   # 下一個還沒開始的現貨開盤
        if jn>=len(B): continue
        xo=utc(B[jn][0],oa,tz); bx=[np.searchsorted(t,xc),np.searchsorted(t,xo)]
        if max(bx)>=len(t): continue
        R=np.full((2,len(QM),2,len(SL)),np.nan); q=[]; bad=False
        for m,n in enumerate(QM):
            i=np.searchsorted(t,T0+n)
            if i>=len(t) or t[i]>T0+n+5: bad=True; break
            q.append((o[i]-p0)/A)
            for w in range(2):
                if bx[w]<=i: bad=True; break
                scan(o,h,l,i,bx[w],o[i],A,o[bx[w]],slv,COST,R[w,m])
        if bad: continue
        out.append((D.toordinal(),(p0-Cc)/A,(p0-C_[j])/A,q,R,A,A/C_[j],(dt.datetime.utcfromtimestamp(t[bx[0]]*60).date()-D).days,(B[jn][0]-D).days,C_[j]>=ma[j]))
    np.savez(S+f'ver/s3/fxn_{k}.npz',D=np.array([x[0] for x in out]),Gc=np.array([x[1] for x in out]),Go=np.array([x[2] for x in out]),Q=np.array([x[3] for x in out]),R=np.array([x[4] for x in out]),A=np.array([x[5] for x in out]),v=np.array([x[6] for x in out]),gc=np.array([x[7] for x in out]),go=np.array([x[8] for x in out]),own60=np.array([x[9] for x in out]))
    return k,len(out),str(dt.date.fromordinal(out[0][0])),str(dt.date.fromordinal(out[-1][0]))
if __name__=='__main__':
    with Pool(2) as P:
        for r in P.imap_unordered(one,sys.argv[1:] or list(IX)): print(*r,flush=True)
