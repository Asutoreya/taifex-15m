"""把 1,096 種進場 × 16 組停損停利 × 多空兩邊的結果先算好，之後做隨機對照、逐年挑選都很快。"""
from fam2 import *
import time, sys
from numba import prange
SL3=(.35,.5,.75,1.); TP3=(0,.5,1.,1.5); CB=[(a,b) for a in SL3 for b in TP3]; NC=len(CB)
def build():
    S=allsig2(); off=[0]; I=[];S_=[];D_=[];X=[];E=[];F_=[];names=[]
    for fam,nm,i0,s,dl,d in S:
        o=np.argsort(i0,kind='stable'); i0,s,dl,d=i0[o],s[o],dl[o],d[o]; ok=dl>=i0; i0,s,dl,d=i0[ok],s[ok],dl[ok],d[ok]
        if len(i0)<60: continue
        a=A[DAY[i0]]; x=np.empty((len(i0),NC,2),np.float32); e=np.empty((len(i0),NC,2),np.int32)
        for k,(sl,tp) in enumerate(CB):
            for q,sd in enumerate((-1,1)):
                R=run(i0,np.full(len(i0),sd),sl*a,tp*a,dl,overlap=True); assert len(R)==len(i0); x[:,k,q]=ret(R)/(a/R[:,3]); e[:,k,q]=R[:,1]
        f,kn=flat_at(i0); names.append((fam,nm)); I.append(i0); S_.append(s); D_.append(DAY[i0]); X.append(x); E.append(e); F_.append(np.where(kn,np.where(f,1,2),0)); off.append(off[-1]+len(i0))
    return names,np.array(off),np.concatenate(I),np.concatenate(S_).astype(np.int8),np.concatenate(D_).astype(np.int32),np.concatenate(X),np.concatenate(E),np.concatenate(F_).astype(np.int8)
@njit(parallel=True,cache=True)
def tstats(off,I,S_,D_,X,E,F_,eps,nc,d0,d1):
    M=len(off)-1; T=np.full((M,nc,8),np.nan)                             # n,平均,t,勝率 全部｜空手
    for m in prange(M):
        for k in range(nc):
            busy=-1; n=0; s1=0.; s2=0.; w=0; fn=0; f1=0.; f2=0.; fw=0
            for j in range(off[m],off[m+1]):
                if D_[j]<d0 or D_[j]>d1: continue
                if I[j]<=busy: continue
                q=1 if S_[j]*eps[D_[j]]>0 else 0; x=X[j,k,q]; busy=E[j,k,q]; n+=1; s1+=x; s2+=x*x; w+=x>0
                if F_[j]==1: fn+=1; f1+=x; f2+=x*x; fw+=x>0
            if n>1: mu=s1/n; v=(s2/n-mu*mu)*n/(n-1); T[m,k,0]=n; T[m,k,1]=mu; T[m,k,2]=mu/np.sqrt(v/n) if v>0 else 0; T[m,k,3]=w/n
            if fn>1: mu=f1/fn; v=(f2/fn-mu*mu)*fn/(fn-1); T[m,k,4]=fn; T[m,k,5]=mu; T[m,k,6]=mu/np.sqrt(v/fn) if v>0 else 0; T[m,k,7]=fw/fn
    return T
def load():
    z_=np.load(W+'fast.npz',allow_pickle=True); I_=z_['I']; f_,k_=flat_at(I_); return [tuple(x) for x in z_['names']],z_['off'],I_,z_['S'],z_['D'],z_['X'],z_['E'],np.where(k_,np.where(f_,1,2),0).astype(np.int8)
if __name__=='__main__':
    t=time.time(); B=build(); names,off,I,S_,D_,X,E,F_=B; print('算好',len(names),'種',round(time.time()-t),'秒',X.nbytes>>20,'MB'); 
    np.savez('fast.npz',off=off,I=I,S=S_,D=D_,X=X,E=E,F=F_,names=np.array(names,dtype=object),allow_pickle=True)
    e1=np.ones(ND,np.int64); t=time.time(); T=tstats(off,I,S_,D_,X,E,F_,e1,NC,0,ND); print('一輪',round(time.time()-t,2)); t=time.time(); T=tstats(off,I,S_,D_,X,E,F_,e1,NC,0,ND); print('一輪',round(time.time()-t,2)); np.save('fast_T.npy',T)
