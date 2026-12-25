"""5 年內碰到 −35% 的機率：區塊重抽（20 天）現行與 81 組鄰近的日報酬；再加上『抱單時碰到大跳空』（2020 起真的發生 5 次 ≤−5.9%，規則都剛好空手）。"""
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/ver/s1')
from acct import *
from multiprocessing import Pool
def one(a):
    p,small=a; z_,o_=(None,None) if p is None else zz(p); R_,tx,_=rules(start=S0,end=S1,small=small,**({} if p is None else dict(ZT=z_,ZO=o_))); A=A2(R_,tx,S0); r=daily(A); C={b['d']:b['c'] for b in tx}
    lev=np.array([max(0.,a[2]*10*C[a[0]]/(a[1]*4e9)) for a in A]); return r,lev
GAP=np.array([-.060,-.10,-.059,-.063,-.072]); 
def mc(sets,rng,n=20000,yrs=5,blk=20,lam=0.):
    T_=252*yrs; hit=0; term=[]; md=[]
    for _ in range(n//1000):
        r,lev=sets[rng.integers(len(sets))]; m=len(r); s=rng.integers(0,m-blk,(1000,T_//blk+1)); idx=(s[:,:,None]+np.arange(blk)).reshape(1000,-1)[:,:T_]; x=r[idx].copy(); 
        if lam:
            L=lev[idx]; ev=(rng.random(x.shape)<lam/252)&(L>0); g=GAP[rng.integers(0,5,x.shape)]; x=np.where(ev,np.maximum(-.99,L*g),x)
        v=np.cumprod(1+x,1); d=v/np.maximum.accumulate(np.c_[np.ones(1000),v],1)[:,1:]-1; hit+=(d.min(1)<=-.35).sum(); term+=list(v[:,-1]**(1/yrs)-1); md+=list(d.min(1))
    return hit/n*100,np.median(term)*100,np.median(md)*100,np.percentile(md,5)*100
if __name__=='__main__':
    rng=np.random.default_rng(7)
    for small in(False,True):
        with Pool(2) as P: X=P.map(one,[(p,small) for p in [None]+NB],chunksize=6)
        print('\n==','1.5 倍' if small else '標準')
        for nm,ss in (('現行參數',X[:1]),('81 組鄰近（每條隨機抽一組）',X[1:])):
            for lam,ln in ((0,'照歷史'),(5/8.4,'加上大跳空：一年 0.6 次、抱單時才中（≈一年 0.27 次）')):
                h,t,m,w=mc(ss,rng,lam=lam,n=40000); print(f'  {nm} {ln}：5 年內碰 −35% {h:4.1f}%｜年化中位 {t:.0f}%｜最大回檔中位 {m:.0f}%、最差 5% {w:.0f}%')
