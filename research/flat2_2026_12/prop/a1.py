"""A1 早盤跳空＋10:00 確認（gap10 原封不動）放到其他期交所商品。成本用 A0 的價差＋手續費稅。"""
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/prop')
from lib import *
CO=dict(TX=.00025,MTX=.00025,TE=.0004,TF=.00045,XIF=.0007,UDF=.0003,UNF=.00045,SPF=.0008,TGF=.0006,GDF=.0006,TJF=.0009,ZEF=.00035,ZFF=.0005)
ENDC=np.where(SETT,283,298)
def gap(q,th=.2,k=74,sl=.75,tp=1.5,cost=.0004,mask=None,delay=0,ref='auto'):
    rf=np.where(np.isfinite(q.NC)&q.HN,q.NC,q.PC0) if ref=='auto' else q.PC0
    A=q.PAp*rf; g=(q.OP-rf)/A; p=q.dC[:,k].astype(float); s=np.where((abs(g)>th)&(np.sign(p-q.OP)==np.sign(g))&(q.OPJ<=15),np.sign(g),0); m=(s!=0)&np.isfinite(A)&~SYN
    if mask is not None: m&=mask
    r=np.flatnonzero(m); R=walk2(q.dO,q.dH,q.dL,q.dC,np.nan_to_num(q.dV),r,np.full(len(r),k+1+delay),ENDC[r],s[r].astype(np.int64),sl*A[r],tp*A[r]); x=R[:,0]/A[r]-cost*R[:,3]/A[r]; ok=np.isfinite(x); return r[ok],s[r][ok],x[ok],R[ok]
if __name__=='__main__':
    B4=np.array([d<'2017-05-16' for d in DATES]); UP=PC>MA60
    base=None
    for k in (sys.argv[1:] or ('TX','TE','TF','XIF','ZEF','ZFF','UDF','UNF','SPF','TGF','GDF','TJF')):
        q=prod(k); r,s,x,R=gap(q,cost=CO[k]); 
        if k=='TX': base=dict(zip(r,s))
        co=np.array([base.get(i,0)*j for i,j in zip(r,s)]); print(desc(x,f'{k:4s}全部'),'拿掉最好5 %+.3f 丟硬幣p %.4f'%(best5(x),rng_flip_p(x)),'| 台指季線下',desc(x[~UP[r]]),'| 季線上 %+.3f'%x[UP[r]].mean(),'| 空手 %s'%desc(x[FLAT[r]]))
        print('      逐年',by(x,YR[r]),'| 台指同天也有訊號同向 n%d %+.3f；台指沒訊號 n%d %+.3f t%.2f；反向 n%d %+.3f'%((co>0).sum(),x[co>0].mean(),(co==0).sum(),x[co==0].mean() if (co==0).any() else 0,tstat(x[co==0]),(co<0).sum(),x[co<0].mean() if (co<0).any() else 0))
