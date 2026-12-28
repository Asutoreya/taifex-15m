"""整片參數＋丟硬幣校正。只看「新的進場」（現在的規則那天沒訊號）和全部日子兩種。每天丟一次硬幣決定方向，1,000 次重跑全部組合。"""
from base9 import *
from numba import prange
KS=(545,555,570,600,630); CB=[(a,b) for a in (.5,.75,1.) for b in (0,1.,1.5)]; P={k:px(k) for k in KS}; u=ap*IP; IX={k:IC(hhmm(k)) for k in KS}
P10=P[600]
# 「現在的規則那天沒訊號」只能用當下知道的：k 分鐘確認時，看 08:45 跳空規則在 k（最晚 10:00）有沒有成立；10:00 以後一律看 10:00
HAS=np.array([ok&(gapc(P845,REF,P[min(k,600)],.2)!=0) for k in KS]); flat0=abs((P845-REF)/A)<=.2; flatC=abs((P845-PC)/A)<=.2
# 每個確認時間 × 停損停利 × 方向 的結果
X=np.full((ND,len(KS),len(CB),2),np.nan)
for a,k in enumerate(KS):
    i=at(ALL,1,k+1); d=np.flatnonzero(ok&(i>=0)&(END>i))
    for b,(sl,tp) in enumerate(CB):
        for q,s in enumerate((-1,1)): R=run(i[d],np.full(len(d),s),sl*A[d],tp*A[d],END[d],overlap=True); X[d,a,b,q]=ret(R)/(A[d]/R[:,3])
hl={}
for k in KS:
    b=at(ALL,1,k); hl[k]=(np.array([H[D0[q]:b[q]+1].max() if ok[q] and b[q]>0 else np.nan for q in ALL]),np.array([L[D0[q]:b[q]+1].min() if ok[q] and b[q]>0 else np.nan for q in ALL]))
S=[]                                       # (類別, 名稱, 確認時間索引, 每天方向)
def add(f,n,a,s): S.append((f,n,a,np.where(ok&np.isfinite(s),s,0).astype(np.int8)))
TH=(.05,.1,.15,.2,.3)
for a,k in enumerate(KS):
    p=P[k]; I=IX[k]; hi,lo=hl[k]
    for t in TH:
        add('F2 期貨09:00跳空',t,a,gapc(P900,REF,p,t)); add('F2c 期貨09:00對昨天日盤收盤',t,a,gapc(P900,PC,p,t)); add('F3 08:45→09:00',t,a,gapc(P900,P845,p,t))
        add('X1 加權第一筆跳空',t,a,gapc(IO,IP,I,t,u)); add('X1b 加權09:01跳空',t,a,gapc(I1,IP,I,t,u))
    for t in (0,.05,.1,.2,.3,.4): add('F4 期貨09:00→確認',t,a,mom(p,P900,t)); add('X2 加權第一筆→確認',t,a,mom(I,IO,t,u)); add('X2b 加權09:01→確認',t,a,mom(I,I1,t,u))
    for ph in (.05,.1,.15,.2,.3):
        for t in (0,.05,.1,.2):
            for nm,fl in (('T1 平開→誘多／誘空→反向',flat0),('T1c 同上（平開＝離昨天日盤收盤）',flatC)):
                x=fl&((hi-P845)/A>ph)&((p-P845)/A<-t); y=fl&((P845-lo)/A>ph)&((p-P845)/A>t); add(nm,(ph,t),a,np.where(x&~y,-1,np.where(y&~x,1,0)))
            if ph<=.15:
                b=(P900-P845)/A; q=(p-P900)/A; add('T2 09:00先拉高→跌破09:00',(ph,t),a,np.where(flat0&(b>ph)&(q<-t),-1,np.where(flat0&(b<-ph)&(q>t),1,0)))
fam=[s[0] for s in S]; Kx=np.array([s[2] for s in S]); SG=np.array([s[3] for s in S])
@njit(parallel=True)
def grid(SG,Kx,X,eps,mask,nmin):
    M=len(SG); nc=X.shape[2]; T=np.full((M,nc,3),np.nan)
    for m in prange(M):
        for c in range(nc):
            n=0; a=0.; b=0.
            for d in range(SG.shape[1]):
                if SG[m,d]==0 or not mask[Kx[m],d]: continue
                x=X[d,Kx[m],c,1 if SG[m,d]*eps[d]>0 else 0]
                if np.isnan(x): continue
                n+=1; a+=x; b+=x*x
            if n>=nmin: mu=a/n; T[m,c,0]=n; T[m,c,1]=mu; T[m,c,2]=mu/np.sqrt((b/n-mu*mu)/(n-1))
    return T
if __name__=='__main__':
    one1=np.ones(ND,np.int8); rng=np.random.default_rng(7); fs=list(dict.fromkeys(fam)); fam=np.array(fam); N=1000
    print('組合數',len(S)*len(CB))
    for nm,mask in (('新的進場（全部日子）',ok&~HAS),('新的進場（空手日）',ok&~HAS&NOPOS),('全部日子',np.repeat(ok[None],len(KS),0))):
        T=grid(SG,Kx,X,one1,mask,40); nul=[]
        for _ in range(N): t=grid(SG,Kx,X,rng.choice(np.array([-1,1],np.int8),ND),mask,40); nul.append([np.nanmedian(t[fam==f][:,:,2]) for f in fs]+[np.nanmax(t[:,:,2])])
        nul=np.array(nul); mt=np.array([np.nanmedian(T[fam==f][:,:,2]) for f in fs]); zm=(mt-nul[:,:-1].mean(0))/nul[:,:-1].std(0); zn=((nul[:,:-1]-nul[:,:-1].mean(0))/nul[:,:-1].std(0)).max(1)
        print('\n==',nm,'最好一格 t %.2f，丟硬幣時最好一格 t 的 95%% 位 %.2f，校正 p %.3f'%(np.nanmax(T[:,:,2]),np.quantile(nul[:,-1],.95),np.mean(nul[:,-1]>=np.nanmax(T[:,:,2]))))
        for j,f in enumerate(fs):
            v=T[fam==f]; g=v[:,:,1]; print('%-22s'%f,'中位筆數 %4d'%np.nanmedian(v[:,:,0]),'中位每筆 %+.3f'%np.nanmedian(g),'賺的格子 %3.0f%%'%(100*np.nanmean(g[np.isfinite(g)]>0)),'中位 t %+.2f'%mt[j],'單類 p %.3f'%np.mean(nul[:,j]>=mt[j]),'校正 p %.3f'%np.mean(zn>=zm[j]),'最好一格 %+.3f t %.1f'%(np.nanmax(g),np.nanmax(v[:,:,2])))
        i=np.unravel_index(np.nanargmax(T[:,:,2]),T.shape[:2]); s=S[i[0]]; print('最好一格：',s[0],s[1],hhmm(KS[s[2]]),CB[i[1]],T[i])
