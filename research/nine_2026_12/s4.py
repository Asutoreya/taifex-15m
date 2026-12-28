"""不等 10:00：先拉高 >φ 之後，第一次 1 分K 收盤跌破基準（08:45 開盤或 09:00 價）θ 就放空（反過來做多），09:01 到截止時間。每天最多一次。丟硬幣校正 1,000 次。"""
from base9 import *
CB=[(a,b) for a in (.5,.75,1.) for b in (0,1.,1.5)]
g=(P845-REF)/A; flat0=abs(g)<=.2; c1=at(ALL,1,541)
@njit
def trig(D0,c1,A,base,use,H,L,C,END,ph,th,maxn):
    n=len(D0); I=np.full(n,-1); S=np.zeros(n,np.int64)
    for d in range(n):
        if not use[d] or c1[d]<0 or np.isnan(base[d]): continue
        hi=-1e18; lo=1e18
        for i in range(D0[d],min(c1[d]+maxn,END[d]-1)):
            hi=max(hi,H[i]); lo=min(lo,L[i])
            if i<c1[d]: continue
            x=(C[i]-base[d])/A[d]
            if (hi-base[d])/A[d]>ph and x<-th: I[d]=i+1; S[d]=-1; break
            if (base[d]-lo)/A[d]>ph and x>th: I[d]=i+1; S[d]=1; break
    return I,S
rows=[]
for bn,base in (('08:45 開盤',P845),('09:00 價',P900)):
    for fn,fl in (('平開',flat0),('不限',np.ones(ND,bool))):
        for ph in (.05,.1,.15,.2,.3):
            for th in (0,.05,.1,.2):
                for mx in (30,60,90):
                    I,S=trig(D0,c1,A,base,ok&fl,H,L,C,END,ph,th,mx); d=np.flatnonzero(I>=0); r=np.full((ND,len(CB),2),np.nan)
                    for b,(sl,tp) in enumerate(CB):
                        for q,s in enumerate((-1,1)): R=run(I[d],np.full(len(d),s),sl*A[d],tp*A[d],END[d],overlap=True); r[d,b,q]=ret(R)/(A[d]/R[:,3])
                    rows.append((bn,fn,ph,th,mx,S,r))
G=np.array([x[5] for x in rows],np.int8); X=np.array([x[6] for x in rows]); lab=np.array([x[0]+'｜'+x[1] for x in rows]); 
from numba import prange
@njit(parallel=True)
def grid(G,X,eps,mask):
    M,D,Cn=X.shape[0],X.shape[1],X.shape[2]; T=np.full((M,Cn,3),np.nan)
    for m in prange(M):
        for c in range(Cn):
            n=0;a=0.;b=0.
            for d in range(D):
                if G[m,d]==0 or not mask[d]: continue
                x=X[m,d,c,1 if G[m,d]*eps[d]>0 else 0]
                if np.isnan(x): continue
                n+=1;a+=x;b+=x*x
            if n>=40: mu=a/n; T[m,c,0]=n;T[m,c,1]=mu;T[m,c,2]=mu/np.sqrt((b/n-mu*mu)/(n-1))
    return T
rng=np.random.default_rng(5); e1=np.ones(ND,np.int8); L_=list(dict.fromkeys(lab))
for nm,mask in (('全部日子',ok),('空手日',ok&NOPOS)):
    T=grid(G,X,e1,mask); Rv=grid(G,X,-e1,mask); nul=[]
    for _ in range(1000): t=grid(G,X,rng.choice(np.array([-1,1],np.int8),ND),mask); nul.append([np.nanmedian(t[lab==l][:,:,2]) for l in L_]+[np.nanmax(t[:,:,2])])
    nul=np.array(nul); print('==',nm,'組合',T.shape[0]*T.shape[1],'最好一格 t %.2f 校正 p %.3f'%(np.nanmax(T[:,:,2]),np.mean(nul[:,-1]>=np.nanmax(T[:,:,2]))))
    for j,l in enumerate(L_):
        v=T[lab==l]; w=Rv[lab==l]; print('  %-16s'%l,'中位筆數 %4d 每筆 %+.3f 賺的格子 %3.0f%% t %+.2f 單類 p %.3f'%(np.nanmedian(v[:,:,0]),np.nanmedian(v[:,:,1]),100*np.nanmean(v[:,:,1]>0),np.nanmedian(v[:,:,2]),np.mean(nul[:,j]>=np.nanmedian(v[:,:,2]))),'｜反過來做 每筆 %+.3f 賺的格子 %3.0f%% t %+.2f'%(np.nanmedian(w[:,:,1]),100*np.nanmean(w[:,:,1]>0),np.nanmedian(w[:,:,2])))
