"""引擎核對：和線上程式（health.run＋health.equity）逐日比。"""
from zs import *
import time
def chk(seg,p=P0,Z=None):
    s=SG[seg]; tx,es,z,o,fl,D1,st=inputs(seg,p) if Z is None else Z
    R=HL.run(tx,z,o,fl,D1,st); r=HL.rets(HL.equity(tx,R,es,st)); r=np.array([r[d] for d in sorted(r)])
    e,x=s.base(s.arr(z),s.arr(o)); d1=np.array([(D1 or {}).get(d,{}).get('k',-9.) for d in s.D],float)
    # live()：只算起始日之後的訊號
    e=e.copy(); x=x.copy(); e[:s.i0]=False; x[:s.i0]=False
    out,q,tr=s.run(e,x,full=True,cf=0.,ce=0.,d1k=d1); return np.abs(r-q).max(),m3(r),out,len(R['txL'][1]),len(R['runs']),int((tr[:,0]==1).sum()),int((tr[:,0]==-1).sum())
if __name__=='__main__':
    SG={k:Seg(k) for k in('new','old')}
    for seg in SG:
        print(seg,chk(seg))
        w=0
        for p in NB[::3]: a=chk(seg,p); w=max(w,a[0])
        print('鄰近參數最大日差',w)
    # 假訊號
    s=SG['new']; w=0; dz=[d for d in s.D if d in ZT]
    for k in range(60,1900,90):
        z,o,d1=shiftz(ZT,dz,k),shiftz(ZO,dz,k),shiftz(DAY1,dz,k); a=chk('new',Z=(TN,ES,z,o,FL,d1,S0)); w=max(w,a[0])
    print('錯開日期最大日差',w)
    e,x=s.base(s.arr(ZT),s.arr(ZO)); t=time.time(); 
    for _ in range(1000): s.run(e,x)
    print('每次',(time.time()-t),'ms'); print('含成本',s.run(e,x).round(3)); so=SG['old']; e,x=so.base(so.arr(zold(P0)),so.arr({})); print('舊段含成本',so.run(e,x).round(3))
