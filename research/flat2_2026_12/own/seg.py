"""整張『時段→時段』表一起校正：13 個時間點，任兩點之間的走勢當訊號、之後任兩點當持有，順勢／逆勢 × 門檻 .2/.35/.5（取三個門檻 t 的中位數，扣成本）。
虛無：把持有報酬整段平移（所有組合用同一個平移，保留組合之間的相關），記錄整張表最大的 t → 真的前幾名的校正 p。"""
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/w')
from sz0 import *
from numba import njit,prange
a=np.arange(ND); u=np.where(DST,390,450); K17=np.array([d>='2017-05-16' for d in DATES]); lastm=np.where(SETT,283,298)
P=np.c_[PC,nO[:,0],nO[:,150],nO[a,u],nO[a,u+30],nO[a,u+90],nC[:,-1],day_o,dO[:,30],dC[:,74],dO[:,165],dO[:,240],dC[a,lastm]]; NMS=['昨收','15:00','17:30','美開','美開+30','美開+90','05:00','08:45','09:15','10:00','11:30','12:45','收盤']
ok=HASN&~SYN&np.isfinite(PA)&K17&np.isfinite(P).all(1); idx=np.flatnonzero(ok); P=P[idx]; A=PA[idx][:,None]; c=(COST*P[:,7]/PA[idx])
S_=[(i,j) for i in range(13) for j in range(i+1,13)]; M=np.stack([(P[:,j]-P[:,i])/A[:,0] for i,j in S_],1)
pairs=np.array([(x,y) for x,(i,j) in enumerate(S_) for y,(p,q) in enumerate(S_) if p>=j]); TH=np.array([.2,.35,.5])
@njit(parallel=True,cache=True)
def tab(M,pairs,c,TH,mask,sh):
    n=M.shape[0]; out=np.zeros((len(pairs),2))
    for z in prange(len(pairs)):
        x,y=pairs[z]; tf=np.zeros(3); tr_=np.zeros(3)
        for k in range(3):
            s1=0.;s2=0.;r1=0.;r2=0.;m=0
            for i in range(n):
                h=(i+sh)%n
                if not mask[i]: continue
                v=M[i,x]
                if abs(v)<=TH[k]: continue
                w=M[h,y]*(1. if v>0 else -1.); f=w-c[h]; g=-w-c[h]; s1+=f; s2+=f*f; r1+=g; r2+=g*g; m+=1
            if m>=25:
                a_=s1/m; sd=((s2/m-a_*a_)*m/(m-1))**.5; tf[k]=a_/sd*m**.5; a_=r1/m; sd=((r2/m-a_*a_)*m/(m-1))**.5; tr_[k]=a_/sd*m**.5
        out[z,0]=np.sort(tf)[1]; out[z,1]=np.sort(tr_)[1]
    return out
print(len(idx),'天，組合',len(pairs)*2)
rng=np.random.default_rng(3)
for lab,mk in (('全部',np.ones(len(idx),bool)),('沒台指',NOPOS[idx]),('空手',FLAT[idx]),('季線下',BELOW[idx])):
    T=tab(M,pairs,c,TH,mk,0); nul=np.array([tab(M,pairs,c,TH,mk,int(r)).max() for r in rng.integers(40,len(idx)-40,400)]); o=np.argsort(-T.ravel()); print('==',lab,'整張表最大 t 的虛無 50/90/95 分位',np.round(np.percentile(nul,[50,90,95]),2)); shown=0; seen=set()
    for q in o[:12]:
        z,d=divmod(q,2); x,y=pairs[z]; i,j=S_[x]; p_,r_=S_[y]; print('   t%.2f 校正p=%.3f  %s %s→%s ／ 持有 %s→%s'%(T[z,d],(nul>=T[z,d]).mean(),'順' if d==0 else '逆',NMS[i],NMS[j],NMS[p_],NMS[r_]))
    x=S_.index((5,6)); y=S_.index((7,9)); z=[k for k,v in enumerate(pairs) if v[0]==x and v[1]==y][0]; print('   >> 早盤逆勢單（美開+90→05:00，08:45→10:00 逆）t%.2f 校正p=%.3f 名次 %d'%(T[z,1],(nul>=T[z,1]).mean(),(T.ravel()>T[z,1]).sum()+1))
