"""5 年內從高點掉 35% 的機率：每一組參數（或每一種假訊號）抽一樣多條路徑，減少抽樣誤差。短單：沒有、2%、3%（優勢一半／沒有）。"""
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/ver/s1'); sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/ver/s2')
from q4 import *
import time
def mce(sets,rng,per,lam,yrs=5,blk=20):
    T_=252*yrs; K=len(sets[0][2])+1; H=np.zeros((len(sets),K)); term=[[] for _ in range(K)]
    for si,(lev,r0,sh_) in enumerate(sets):
        m=len(r0); s=rng.integers(0,m-blk,(per,T_//blk+1)); idx=(s[:,:,None]+np.arange(blk)).reshape(per,-1)[:,:T_]; base=r0[idx].astype(np.float32)
        if lam: L=lev[idx]; ev=(rng.random(base.shape)<lam/252)&(L>0); g=GAP[rng.integers(0,5,base.shape)]; base=np.where(ev,np.maximum(-.99,L*g),base)
        for k in range(K):
            x=base if k==0 else np.maximum(-.99,base+sh_[k-1][idx]); v=np.cumprod(1+x,1); d=v/np.maximum(1,np.maximum.accumulate(v,1))-1; H[si,k]=(d.min(1)<=-.35).mean(); term[k]+=list(v[:,-1]**(1/yrs)-1)
    return H.mean(0)*100,H.std(0,ddof=1)/len(sets)**.5*100,[np.median(t)*100 for t in term]
if __name__=='__main__':
    kind=sys.argv[1]; ks=[int(x) for x in np.linspace(40,len(DSX)-40,60)]; VR=[(q,h) for h in (.5,0.) for q in ('cur',.03)]
    for small,cap,nm in((False,1e6,'標準'),(True,4e5,'1.5倍')):
        job=[(p,small,None) for p in NB] if kind=='nb' else [(None,small,k) for k in ks]
        with Pool(2) as P: X=P.map(one4,job,chunksize=6)
        sets=[(np.asarray(lev,np.float32),np.asarray(r),[pct(T,ds,cap,q,h).astype(np.float32) for q,h in VR]) for r,lev,ds,T in X]
        for lam in (0.,5/8.4):
            h,se,md=mce(sets,np.random.default_rng(5),400,lam); print({'nb':'訊號有效','dead':'訊號失效'}[kind],nm,'大跳空' if lam else '照歷史',' '.join('%s %.1f±%.1f%% 年化%.0f%%｜'%(l,a,b,c) for l,a,b,c in zip(['沒短單']+['%s 優勢%d%%'%('2%' if q=='cur' else '3%',h_*100) for q,h_ in VR],h,se,md)),flush=True)
