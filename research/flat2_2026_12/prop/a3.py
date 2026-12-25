"""A3 美股開盤 30 分順勢（night 原封不動）放到其他有夜盤的期交所商品。出場＝隔天 08:45（該商品第一筆），停損 0.75 ATR。"""
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/prop')
from a1 import *
CN=dict(TX=.00025,MTX=.00025,TE=.0005,UDF=.0003,UNF=.00045,SPF=.001,TGF=.0012,ZEF=.0004,BRF=.0035)
U=np.where(DST,390,450)
def nite(q,th=.15,mm=30,sl=.75,cost=.0004,mask=None,nextday=True,delay=0):
    a=np.arange(ND); rf=np.where(np.isfinite(q.PC0),q.PC0,np.nan); A=q.PAp*rf
    p0=q.nB[a,U]; j0=q.nJ[a,U]; p1=q.nC[a,U+mm].astype(float); x=(p1-p0)/A; s=np.where((abs(x)>th)&(j0>=0)&(j0<U+5),np.sign(x),0); m=(s!=0)&np.isfinite(A)&q.HN
    if mask is not None: m&=mask
    r=np.flatnonzero(m); e=(U+mm+delay)[r]; R=walk2(q.nO,q.nH,q.nL,q.nC,np.nan_to_num(q.nV),r,e,np.full(len(r),839),s[r].astype(np.int64),sl*A[r],np.zeros(len(r))); pn=R[:,0].copy()
    h=(R[:,1]==0)&np.isfinite(q.OP[r])
    if nextday: pn[h]=(s[r]*(q.OP[r]-R[:,3]))[h]
    y=pn/A[r]-cost*R[:,3]/A[r]; ok=np.isfinite(y)&(R[:,4]-e<=15); return r[ok],s[r][ok],y[ok],R[ok]
if __name__=='__main__':
    PF=np.r_[False,FLAT[:-1]]&FLAT; BL=~UPTX; base=None
    for k in ('TX','TE','ZEF','UDF','UNF','SPF','TGF','BRF'):
        q=prod(k); r,s,x,R=nite(q,cost=CN[k]); 
        if k=='TX': base=dict(zip(r,s))
        co=np.array([base.get(i,0)*j for i,j in zip(r,s)])
        print(desc(x,f'{k:4s}全部'),'拿掉最好5 %+.3f p %.3f'%(best5(x),rng_flip_p(x)),'| 台指季線下',desc(x[BL[r]]),'| 季線上 %+.3f'%x[~BL[r]].mean(),'| 空手 %s'%desc(x[PF[r]]))
        if k!='TX': print('      台指同晚也有訊號同向 n%d %+.3f；沒訊號 n%d %+.3f t%.2f'%((co>0).sum(),x[co>0].mean(),(co==0).sum(),x[co==0].mean() if (co==0).any() else 0,tstat(x[co==0])),'逐年',by(x,YR[r]))
