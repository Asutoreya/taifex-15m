"""外國指數：跳空（現貨開盤 vs 前一天現貨收盤）>0.2 ATR20、開盤 75 分鐘後還在開盤價同一側 → 順勢，停損 0.75、停利 1.5 ATR、收盤出。高波動有沒有比較好？
高波動定義：絕對（ATR20÷收盤 ≥1.5%）、相對（自己過去 250 天的中位數以上）、連續（log 波動斜率）。標準誤用『同一週整塊重抽』（指數之間高度相關）。"""
import sys,numpy as np,datetime as dt
from numba import njit
O='/tmp/claude-0/s/639170154110/scratchpad/ver/s2/'; IX=['AU200_AUD','JP225_USD','FR40_EUR','NL25_EUR','UK100_GBP','SPX500_USD','NAS100_USD','US2000_USD']
@njit(cache=False)
def walk(o,h,l,c,j,s,sl,tp):
    e=o[j]
    for i in range(j,len(c)):
        if i>j:
            if (o[i]-(e-s*sl))*s<=0: return o[i],1
            if (o[i]-(e+s*tp))*s>0: return o[i],2
        lo=l[i] if s>0 else h[i]; hi=h[i] if s>0 else l[i]
        if (lo-(e-s*sl))*s<=0: return e-s*sl,1
        if (hi-(e+s*tp))*s>0: return e+s*tp,2
    return c[-1],0
def prep(k):
    z=np.load(O+f'fx_{k}.npz'); d=z['d']; o,h,l,c=(z['M'][i].astype(float) for i in range(4)); ok=(np.isfinite(c).mean(1)>.3)&np.array([dt.date.fromisoformat(x).weekday()<5 for x in d]); d,o,h,l,c=d[ok],o[ok],h[ok],l[ok],c[ok]
    # 沒成交的分鐘用前一分鐘收盤補
    for i in range(len(d)):
        m=np.isnan(c[i]); idx=np.where(~m,np.arange(c.shape[1]),-1); f=np.maximum.accumulate(idx); g=f>=0; q=np.flatnonzero(~m)[0]; cc=np.where(g,c[i][np.maximum(f,0)],o[i][q])
        for a in (o,h,l): a[i]=np.where(m,cc,a[i])
        c[i]=cc
    return d,o,h,l,c
def trades(k,wait=75,gk=.2,cost=.0002):
    d,o,h,l,c=prep(k); H,L,C=h.max(1),l.min(1),c[:,-1]; tr=np.r_[np.nan,np.maximum(H[1:]-L[1:],np.maximum(abs(H[1:]-C[:-1]),abs(L[1:]-C[:-1])))]; n=len(d); atr=np.full(n,np.nan)
    for i in range(20,n): atr[i]=tr[i-19:i+1].mean()
    v=atr/C; med=np.array([np.nanmedian(v[max(0,i-250):i+1]) if i>=60 else np.nan for i in range(n)]); out=[]
    for i in range(61,n):
        A=atr[i-1]
        if not np.isfinite(A) or not np.isfinite(med[i-1]): continue
        g=o[i,0]-C[i-1]
        if abs(g)<=gk*A: continue
        s=1 if g>0 else -1
        if (c[i,wait-1]-o[i,0])*s<=0: continue
        x,w=walk(o[i],h[i],l[i],c[i],wait,s,.75*A,1.5*A); e=o[i,wait]; out.append((d[i],((x/e-1)*s-cost)*e/A,v[i-1],v[i-1]/med[i-1]))
    return out
if __name__=='__main__':
    rng=np.random.default_rng(1); D=[]
    for q,k in enumerate(IX):
        T=trades(k); D+=[(q,)+t for t in T]; r=np.array([t[1] for t in T]); v=np.array([t[2] for t in T]); m=np.array([t[3] for t in T]); h=v>=.015; g=m>=1
        f=lambda x:f'{len(x):4d} 筆 {x.mean():+.3f}' if len(x) else '0'
        print(f'{k:11s} 全部 {f(r)}（t {r.mean()/r.std()*len(r)**.5:4.1f}）｜≥1.5% {f(r[h])}、<1.5% {f(r[~h])}｜相對高 {f(r[g])}、相對低 {f(r[~g])}')
    I=np.array([x[0] for x in D]); day=np.array([x[1] for x in D]); r=np.array([x[2] for x in D]); v=np.array([x[3] for x in D]); m=np.array([x[4] for x in D]); wk=np.array([dt.date.fromisoformat(x).toordinal()//7 for x in day]); yr=np.array([int(x[:4]) for x in day])
    def est(idx):
        i,a,b,c=I[idx],r[idx],v[idx],m[idx]; a2=a-np.bincount(i,a,8)[i]/np.bincount(i,minlength=8)[i]
        def df(h):            # 指數固定效果：同一個指數裡高減低，按筆數加權
            n=dn=0.
            for q in range(8):
                x,y=a[(i==q)&h],a[(i==q)&~h]
                if len(x)>5 and len(y)>5: w=1/(1/len(x)+1/len(y)); n+=w*(x.mean()-y.mean()); dn+=w
            return n/dn
        lv=np.log(b); lv=lv-np.bincount(i,lv,8)[i]/np.bincount(i,minlength=8)[i]; return df(b>=.015),df(b>=.0125),df(b>=.02),df(c>=1),df(c>=1.25),(lv@a2)/(lv@lv)*np.log(2)
    e0=np.array(est(np.arange(len(r)))); uw=np.unique(wk); by={w:np.flatnonzero(wk==w) for w in uw}
    bs=np.array([est(np.concatenate([by[w] for w in rng.choice(uw,len(uw))])) for _ in range(400)]); se=bs.std(0)
    for n_,a,b in zip(('≥1.5%','≥1.25%','≥2%','比自己中位高','比自己中位高 25%','波動加倍'),e0,se): print(f'8 指數合併 高－低 {n_:12s} {a:+.3f} ± {b:.3f} ATR（t {a/b:.1f}）')
    for a,b in((2005,2009),(2010,2014),(2015,2020)):
        j=np.flatnonzero((yr>=a)&(yr<=b)); x=est(j); print(a,b,len(j),'筆 平均',round(r[j].mean(),3),'高－低（1.5%、自己中位、波動加倍）',np.round([x[0],x[3],x[5]],3))
