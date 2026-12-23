"""倍數打折：5 年模擬（同 health/calib.py 的 policy，但規則、環境、假訊號都用打折後的倍數重算；0050 不打折）、小帳戶整數口的影響。"""
from lev8 import *
import json
from calib import conf, blocks
FNEW,ONEW=foreign.load(R+'data/foreign.csv'),opt_foreign.load(R+'data/opt_foreign.csv')
def deco(k):
    setk(2.5*k,.15*k,3*k); T2=S.add_ma([dict(b) for b in TX],200,'ma200'); fl=HL.filters(T2,SPX,SOX,VIX); x=HL.decompose(T2,ES,fl['all'],FNEW,ONEW,'2018-08-20',END); e=np.array(x['env']); return k,dict(env=e,sig=np.array(x['nb'])-e,rule=np.array(x['rule']),fk=np.array(x['fakes']))
def world(X,ks,mu,N=4000,H=1260,seed=7):
    """每年 10% 失效、訊號只剩夏普 1.1（回測六成）、參數那塊不再多賺。各倍數用同一批抽樣，所以差別只來自倍數。mu＝1 倍時環境每年報酬。"""
    rng=np.random.default_rng(seed); b=X[1.]; n=len(b['env']); vol=np.array([b['sig'][max(0,i-60):i].std() if i>20 else b['sig'][:60].std() for i in range(n)]); std=np.array([np.clip(b['sig'][i]/max(.0015,vol[i]),-4,4) for i in range(20,n)]); MZ=std.mean()*252**.5
    out={k:[] for k in ks}
    for _ in range(N):
        i=blocks_(rng,n,H); T=int(rng.exponential(10)*252); j=rng.integers(len(b['fk'])); w=(rng.integers(n)+np.arange(H))%n; dead=np.arange(H)>=T
        for k in ks:
            x=X[k]; r=k/1.; cut=(MZ-1.1)/252**.5*np.maximum(vol,.0015)*r; par=x['rule']-x['env']-x['sig']; sh_=b['env'].mean()-mu/252
            e=np.where(dead,x['env'][w],x['env'][i])-sh_*r; s=np.where(dead,(x['fk'][j]-x['env'])[w],(x['sig']-cut)[i]); q=e+s+np.where(dead,0,par[i]-par.mean()); v=np.cumprod(1+q); D=v/np.maximum.accumulate(np.r_[1.,v])[1:]-1; out[k].append((v[-1]**.2-1,v[251]-1,D[:252].min(),D.min()))
    return {k:np.array(v) for k,v in out.items()}
def blocks_(rng,n,H): return np.concatenate([(rng.integers(n)+np.arange(60))%n for _ in range(H//60+1)])[:H]
if __name__=='__main__':
    KS=[1.,.9,.8,.7,.6]
    with Pool(2) as P: X=dict(P.map(deco,KS))
    for k in KS: x=X[k]; print(k,'每年：環境 %.1f 訊號 %.1f 規則 %.1f'%(x['env'].mean()*25200,x['sig'].mean()*25200,x['rule'].mean()*25200))
    for mu,nm in((X[1.]['env'].mean()*252,'環境照 2018～2026'),(.06,'環境每年只有 6%')):
        W=world(X,KS,mu)
        for k in KS: a=W[k]; print(f"{nm} ×{k}：5 年年化中位 {np.median(a[:,0])*100:.0f}%（最差一成 {np.percentile(a[:,0],10)*100:.0f}%）、第 1 年賠錢 {np.mean(a[:,1]<0)*100:.0f}%；1 年內碰 −25% {np.mean(a[:,2]<=-.25)*100:.0f}%、−35% {np.mean(a[:,2]<=-.35)*100:.0f}%；5 年內碰 −25% {np.mean(a[:,3]<=-.25)*100:.0f}%、−35% {np.mean(a[:,3]<=-.35)*100:.0f}%")
    # 小帳戶：資金 cap、口數照今天的指數，從不同季初開始各跑一年
    for cap in(3e5,5e5,1e6):
        for etf in(True,False):
            res={}
            for v in('現行','×0.8'):
                c,r,m,pk=VAR[v]; setk(c,r,m); q=[]
                for s0 in [f'{y}-{mo}-01' for y in range(2018,2026) for mo in('01','04','07','10') if '2018-08'<f'{y}-{mo}']:
                    R_,tx,_=rules(start='2018-08-09',end=END); px=next(b['c'] for b in tx if b['d']>=s0); A=account(R_,tx,cap=cap,mult=10*PX/px,start=s0,etf2=etf); A=A[:252]; w=np.array([x[1] for x in A]); q.append((w[-1]-1,(w/np.maximum.accumulate(np.r_[1.,w])[1:]-1).min()))
                res[v]=np.array(q)
            a,b=res['現行'],res['×0.8']; print(f"起始資金 {cap/1e4:.0f} 萬 {'微台＋正2' if etf else '只有微台'}：一年報酬中位 現行 {np.median(a[:,0])*100:.0f}% → 8 折 {np.median(b[:,0])*100:.0f}%；一年內最大回檔中位 {np.median(a[:,1])*100:.0f}% → {np.median(b[:,1])*100:.0f}%")
    setk()
