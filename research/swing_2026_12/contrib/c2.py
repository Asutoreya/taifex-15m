"""每月固定投入（例子用 2 萬）：不同起始資金、不同倍數的 5／10 年結果，和「每個資金大小最適合幾倍」（動態規劃）。
世界（同 health/calib、lev8_sim 的作法，各倍數用同一批抽樣）：
  A 照回測：直接從 2018～2026 每天的規則報酬抽 60 天區塊。
  B 打折：訊號只剩夏普 1.1（回測約六成）、每年 10% 機率失效、參數那塊不多賺、環境照 2018～2026。
  C 打折＋環境普通：同 B，但環境每年只有 6%。
  D 訊號從第一天就沒用、環境每年 6%。"""
import pickle, sys, os, numpy as np
CA=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','_cache','')
X=pickle.load(open(CA+'_x.pkl','rb')); KS=sorted(X); B=X[1.]; n=len(B['env']); ADD=2.; DM=21
vol=np.array([B['sig'][max(0,i-60):i].std() if i>20 else B['sig'][:60].std() for i in range(n)]); z=np.array([np.clip(B['sig'][i]/max(.0015,vol[i]),-4,4) for i in range(20,n)]); MZ=z.mean()*252**.5; MU0=B['env'].mean()*252
def blocks(rng,N,H,L=60):
    s=rng.integers(0,n,(N,H//L+1)); return ((s[:,:,None]+np.arange(L))%n).reshape(N,-1)[:,:H]
def world(w,N,H,seed=7,ks=KS):
    """{k: (N,H) 每天報酬}"""
    rng=np.random.default_rng(seed); i=blocks(rng,N,H); T=(rng.exponential(10,N)*252).astype(int); j=rng.integers(len(B['fk']),size=N); w0=(rng.integers(0,n,N)[:,None]+np.arange(H))%n
    if w=='D': T[:]=0
    dead=np.arange(H)[None,:]>=T[:,None]; mu=MU0 if w=='B' else .06; out={}
    for k in ks:
        x=X[k]
        if w=='A': out[k]=x['rule'][i].astype(np.float32); continue
        # 環境變差＝這個倍數的環境報酬照比例縮小；訊號那塊的平均照「實際放大了幾倍」縮小（有上限的版本，實際放大比 k 小）
        sh=x['env'].mean()*(1-mu/MU0); ke=x['sig'].std()/B['sig'].std(); cut=(MZ-1.1)/252**.5*np.maximum(vol,.0015)*ke; par=x['rule']-x['env']-x['sig']; al=(x['env']+x['sig']-cut+par-par.mean()-sh); out[k]=np.where(dead,x['fk'][j[:,None],w0]-sh,al[i]).astype(np.float32)
    return out
def simulate(D,W0,pol,add=ADD):
    """pol(W 陣列)→ k 的索引（每月初決定）。回傳 期末資金、每條路徑最大回檔（只看操作，不含投入）、帳戶餘額從最高點掉幾成、投入總額。"""
    A=[D[k] for k in KS]; N,H=A[0].shape; M=H//DM; W=np.full(N,float(W0)); idx=np.ones(N); pk=np.ones(N); dd=np.zeros(N); bp=W.copy(); bd=np.zeros(N); put=W0; r_=np.arange(N)
    S_=np.stack(A) if False else None
    for m in range(M):
        if m: W=W+add; put+=add; bp=np.maximum(bp,W)
        q=pol(W); g=np.empty((N,DM),np.float32)
        for kk in np.unique(q): s=q==kk; g[s]=A[kk][s,m*DM:(m+1)*DM]
        c=np.cumprod(1+np.maximum(g,-.98),1); p=idx[:,None]*c; pk2=np.maximum.accumulate(np.maximum(p,pk[:,None]),1); dd=np.minimum(dd,(p/pk2-1).min(1)); pk=pk2[:,-1]; idx=p[:,-1]
        b=W[:,None]*c; b2=np.maximum.accumulate(np.maximum(b,bp[:,None]),1); bd=np.minimum(bd,(b/b2-1).min(1)); bp=b2[:,-1]; W=b[:,-1]
    return W,dd,bd,put
def const(k): i=KS.index(k); return lambda W: np.full(len(W),i)
def tier(*st):
    """tier((100,1.5),(300,1.25),(None,1.))：低於 100 萬用 1.5 倍，低於 300 萬 1.25 倍，以上 1 倍。"""
    lim=[a for a,_ in st[:-1]]; ks=np.array([KS.index(k) for _,k in st]); return lambda W: ks[np.searchsorted(lim,W,side='right')]
def ce(W,g): W=np.maximum(W,.5); return float(np.exp(np.log(W).mean())) if g==1 else float((W**(1-g)).mean()**(1/(1-g)))
def dp(D,years,g,add=ADD,grid=np.exp(np.linspace(np.log(3),np.log(20000),220)),S=6000,seed=3,ks=None):
    """每個月選一次倍數，讓期末資金的 CRRA 效用最大。回傳 (grid, 每個剩餘月數的最佳倍數)。add=0 就是沒有投入。"""
    ks=ks or KS; N,H=D[ks[0]].shape; M=H//DM; rng=np.random.default_rng(seed); P=np.stack([np.maximum(np.prod(1+D[k][:,:M*DM].reshape(N,M,DM).astype(float),2),.02).ravel() for k in ks]); P=P[:,rng.choice(P.shape[1],S,replace=False)]; lg=np.log(grid); u=(lambda w:np.log(w)) if g==1 else (lambda w:w**(1-g)/(1-g)); V=u(grid); pol=[]
    for t in range(years*12):
        # V 在 log(W) 上內插；CRRA 用確定等值轉換避免數值太小
        cv=lambda w: np.interp(np.log(w),lg,V) if g==1 else -np.exp(np.interp(np.log(w),lg,np.log(-V)))
        Q=np.stack([cv(np.clip((grid[:,None]+add)*P[a][None,:],grid[0],grid[-1])).mean(1) for a in range(len(ks))]); pol.append(np.array(ks)[Q.argmax(0)]); V=Q.max(0)
    return grid,pol
if __name__=='__main__':
    print('環境每年 %.1f%%、訊號夏普 %.2f'%(MU0*100,MZ))
    for w in 'ABCD':
        D=world(w,4000,1260); print('\n世界',w)
        for k in KS:
            r=D[k]; v=np.cumprod(1+r.astype(float),1); g=v[:,-1]**.2-1; d=(v/np.maximum.accumulate(v,1)-1).min(1); print('  ×%.2f 5年年化中位%6.1f%% 最差一成%6.1f%% 期望對數成長%6.1f%% ｜回檔中位%6.1f%% ≤−35%%:%3.0f%% ≤−50%%:%3.0f%% ｜最差一天%6.1f%%'%(k,np.median(g)*100,np.percentile(g,10)*100,np.log(np.maximum(v[:,-1],1e-6)).mean()/5*100,np.median(d)*100,(d<=-.35).mean()*100,(d<=-.5).mean()*100,r.min()*100))
