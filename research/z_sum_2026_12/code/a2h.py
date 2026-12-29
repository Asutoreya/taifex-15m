"""A 的假訊號：現行規則用真的 z，只有「總和」用的 z 整段錯開日期；每一份都把全部組合重跑、也挑最好的。"""
from a1 import *
import time,pickle
HOW=sys.argv[3]
_S={}
def setup():
    if not _S: _S['x']=data('new')
    return _S['x']
def shift(s,x,k):
    """從有資料的那段整段往後轉 k 天。"""
    I=np.flatnonzero(~np.isnan(x)); o=x.copy(); o[I]=np.roll(x[I],k); return o
def nul(a):
    k,ws=a; s,z,zo=setup(); out={}
    for w in ws:
        K,O=fam(s,z,zo,shift(s,z,k),shift(s,zo,k),w,how=HOW); out[w]=O[:,[0,1,4,6]].astype(np.float32)
    return out
if __name__=='__main__':
    ws=sys.argv[1]; m=int(sys.argv[2]); t=time.time(); s,z,zo=setup(); n=int((~np.isnan(z)).sum()); ks=[int(k) for k in np.linspace(60,n-60,m)]
    with Pool(4) as P: R_=P.map(nul,[(k,ws) for k in ks],chunksize=2)
    B=bline(s,z,zo)
    for w in ws:
        K,O=fam(s,z,zo,z,zo,w,how=HOW); nmS=np.array([k[0] for k in K]); X=np.stack([r[w] for r in R_]); b=B[[0,1,4,6]]; dT=O[:,[0,1,4,6]]-b; dF=X-b
        pass
        for nm in dict.fromkeys(nmS):
            j=nmS==nm; sc=lambda D:np.where((D[...,0]>=0)&(D[...,2]>=0)&(D[...,3]>=0),D[...,1],-9.); T=sc(dT[j]); F=sc(dF[:,j]); tb=T.max(); fb=F.max(1); cT=(T>=.03).sum(); cF=(F>=.03).sum(1)
            mT=np.median(dT[j,1]); mF=np.median(dF[:,j,1],axis=1)
            i1=np.flatnonzero(j)[np.argmax(T)]; print(f"{HOW} {nm:8s} 最好 {tb:+.3f} 假中位 {np.median(fb):+.3f} 追上 {np.mean(fb>=tb):.0%}｜過三關 {cT} 假中位 {np.median(cF):.0f} 追上 {np.mean(cF>=cT):.0%}｜中位 {mT:+.3f} 假 {np.median(mF):+.3f} 追上 {np.mean(mF>=mT):.0%}｜{K[i1][1:]}")
    
