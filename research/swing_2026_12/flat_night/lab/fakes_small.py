"""外資訊號沒用的 60 個世界：小帳戶加大（×1.5、上限 3.75）vs 一般；規則帳戶碰到 −35% 暫停線時，加大的帳戶已經掉多少。"""
import sys; sys.path.insert(0,'/home/claude/work/repo/research/swing_2026_12/regime')
from base import *
import pickle
Zt={l:zc(OLD,l,60) for l in(4,5,6)}; Zo={l:zc(ORR,l,60) for l in(4,5,6)}
def setk2(k,m): swing.lev_cap.__defaults__=(2.5*k,.15*k); swing.open_lev.__defaults__=(2.5*k,.15*k); swing.MAX_LEV=m
def one(seed,start='2000-01-04',blk=40):
    rng=np.random.default_rng(seed); pick=[]
    while len(pick)<len(FN): s=rng.integers(0,len(CAL)-blk); pick+=CAL[s:s+blk]
    m=dict(zip(FN,pick)); g=lambda Z:{d:Z[q] for d,q in m.items() if q in Z}; out={}
    for l in(4,5,6):
        for nm,k,mx in(('n',1.,3.),('s',1.5,3.75)):
            setk2(k,mx); R_=HL.run(TXS,g(Zt[l]),g(Zo[l]),FLL,g(DAY1),start); eq=HL.rets(HL.equity(TXS,R_,ESL,start)); ds=sorted(eq); out[(l,nm)]=np.array([eq[d] for d in ds],np.float32)
    setk2(1.,3.); return out
if __name__=='__main__':
    from multiprocessing import Pool
    with Pool(2) as p: F=p.map(one,range(60),chunksize=5)
    pickle.dump(F,open('/home/claude/work/lab/fakes_small.pkl','wb'))
    def S(r): v=np.cumprod(1+r); return (v[-1]**(252/len(r))-1)*100,(v/np.maximum.accumulate(np.r_[1.,v])[1:]-1).min()*100
    def hit(r,x,h,step=21):
        v=np.cumprod(1+r); c=t=0
        for i in range(0,len(r)-h,step): w=np.r_[1.,v[i:i+h]/(v[i-1] if i else 1.)]; c+=(w/np.maximum.accumulate(w)-1).min()<=x; t+=1
        return c/t*100
    f=lambda i,k:F[i][k].astype(float); av=lambda i,s:np.mean([f(i,(l,s)) for l in(4,5,6)],0)
    for nm,g in(('一般',lambda i:f(i,(5,'n'))),('加大',lambda i:f(i,(5,'s'))),('一般 4/5/6',lambda i:av(i,'n')),('加大 4/5/6',lambda i:av(i,'s'))):
        X=np.array([[*S(g(i)),hit(g(i),-.35,252),hit(g(i),-.35,756),hit(g(i),-.35,1260),hit(g(i),-.5,756),hit(g(i),-.5,1260)] for i in range(60)]); print(nm,'年化中位%.1f 回檔中位%.1f｜平均機率：1年內−35%% %.0f%%、3年內 %.0f%%、5年內 %.0f%%；3年內−50%% %.0f%%、5年內 %.0f%%'%(np.median(X[:,0]),np.median(X[:,1]),*X[:,2:].mean(0)))
    q=[]
    for i in range(60):
        a,b=f(i,(5,'n')),f(i,(5,'s'))
        for s0 in range(0,len(a)-252,63):       # 每季開始一個帳戶
            va,vb=np.cumprod(1+a[s0:]),np.cumprod(1+b[s0:]); da=va/np.maximum.accumulate(np.r_[1.,va])[1:]-1; db=vb/np.maximum.accumulate(np.r_[1.,vb])[1:]-1; j=np.flatnonzero(da<=-.35)
            if len(j): q.append(db[j[0]])
    q=np.array(q)*100; print('規則帳戶第一次碰到 −35%% 時，加大的帳戶從高點：中位 %.0f%%，5～95 分位 %s'%(np.median(q),np.percentile(q,[5,95]).round(0)))
    q=[]
    for i in range(60):
        a,b=f(i,(5,'n')),f(i,(5,'s'))
        for s0 in range(0,len(a)-252,63):
            va,vb=np.cumprod(1+a[s0:]),np.cumprod(1+b[s0:]); da=va/np.maximum.accumulate(np.r_[1.,va])[1:]-1; db=vb/np.maximum.accumulate(np.r_[1.,vb])[1:]-1; j=np.flatnonzero(db<=-.35)
            if len(j): q.append(da[j[0]])
    q=np.array(q)*100; print('加大的帳戶第一次碰到 −35%% 時，規則帳戶：中位 %.0f%%，5～95 分位 %s'%(np.median(q),np.percentile(q,[5,95]).round(0)))
