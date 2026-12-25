"""規格 2 的外國驗證（快查）：L＝(美股收盤前後 21:00 UTC 價 − 美股開盤 90 分後價)/自己的 ATR20；|L|>0.4 → 隔天自己現貨開盤反著做 75 分鐘、停損 0.75 ATR。"""
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/ver/s3')
from fxn import *
def fd(k):
    tz,oa,cb=IX[k]; X=[]
    for f in sorted(glob.glob(D_+k+'/*/*.csv')): X.append(pd.read_csv(f,usecols=['time','open','high','low','close'],dtype={'open':'f4','high':'f4','low':'f4','close':'f4'}))
    x=pd.concat(X); t=pd.to_datetime(x['time'],format='%Y-%m-%d %H:%M:%S').values.astype('datetime64[m]').astype('int64'); od=np.argsort(t,kind='stable'); t=t[od]; o,h,l,c=(x[n].values[od].astype(float) for n in('open','high','low','close')); keep=np.r_[True,np.diff(t)>0]; t,o,h,l,c=t[keep],o[keep],h[keep],l[keep],c[keep]
    d0=dt.datetime.utcfromtimestamp(t[0]*60).date(); d1=dt.datetime.utcfromtimestamp(t[-1]*60).date(); B=[]
    for q in range((d1-d0).days+1):
        d=d0+dt.timedelta(days=q)
        if d.weekday()>4: continue
        a,b=np.searchsorted(t,[utc(d,oa,tz),utc(d,cb,tz)])
        if b-a>=.3*(cb-oa): B.append((d,a,b,h[a:b].max(),l[a:b].min(),c[b-1]))
    H_,L_,C_=(np.array([b[j] for b in B]) for j in(3,4,5)); tr=np.r_[np.nan,np.maximum(H_[1:]-L_[1:],np.maximum(abs(H_[1:]-C_[:-1]),abs(L_[1:]-C_[:-1])))]; out=[]
    for i in range(61,len(B)):
        d,a,b=B[i][:3]; T1=utc(d,oa,tz); E=d-dt.timedelta(days=1 if d.weekday() else 3); A=tr[i-20:i].mean(); u0=utc(E,570,'America/New_York')+90; u1=int(dt.datetime(E.year,E.month,E.day,21,0,tzinfo=dt.timezone.utc).timestamp())//60; i0,i1=np.searchsorted(t,[u0,u1])-1
        if t[i0]<u0-10 or t[i1]<u1-70 or u1>=T1: continue
        z=(c[i1]-c[i0])/A
        if abs(z)<=.4 or b-a<80: continue
        s=-1 if z>0 else 1; e=o[a]; j=np.searchsorted(t,T1+75); R=np.zeros((2,1)); scan(o,h,l,a,j,e,A,c[j-1],np.array([.75]),COST,R); out.append((d.toordinal(),R[0 if s>0 else 1,0],abs(z)))
    return k,np.array(out)
if __name__=='__main__':
    sys.argv=['x']; import fxa
    with Pool(2) as P: X=P.map(fd,['AU200_AUD','JP225_USD','FR40_EUR','NL25_EUR','UK100_GBP'])
    for k,a in X:
        tw=fxa.up[np.searchsorted(fxa.to,a[:,0],side='right')-1]; f=lambda r:f'{len(r):4d} 筆 {r.mean():+.3f} (t {r.mean()/r.std(ddof=1)*len(r)**.5:4.1f})'; print(f'{k:10s} 全部 {f(a[:,1])}｜台股季線下 {f(a[~tw,1])}｜季線上 {f(a[tw,1])}',str(dt.date.fromordinal(int(a[0,0]))),'起')
