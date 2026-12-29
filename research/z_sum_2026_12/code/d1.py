"""兩個還站得住的補強：①抱多單途中期貨 z 總和夠高 → 加大 ×1.5；②空手時（期貨＋選擇權）總和太低 → 不抱 0050。逐筆、分段、拿掉最好的、隨機對照。"""
from a1 import *
s,z,zo=data('new'); so,zp,nn=data('old'); e0,x0=s.base(z,zo); eo,xo=so.base(zp,nn); B,rb,tb=s.run(e0,x0,full=True); Bo=so.run(eo,xo)
S_=lambda z,N:zroll(z,N)
def yr(r): Y=[d[:4] for d in s.D[s.i0:]]; return {y:np.prod([1+v for v,q in zip(r,Y) if q==y])-1 for y in sorted(set(Y))}
def bst(N,th,z=z): return np.nan_to_num(S_(z,N),nan=-99.)>=th
yb=yr(rb); L=[t for t in tb if t[0]==1]
print('① 加大'); 
for N,th in((3,6),(4,6),(5,6),(5,7.5),(6,6),(6,7.5),(8,6),(8,8),(10,7.5),(15,7.5),(20,6)):
    b=bst(N,th); r,q,t=s.run(e0,x0,bst=b,full=True); o=so.run(eo,xo,bst=bst(N,th,zp)); ev=[]
    for x in L:
        j=next((j for j in range(int(x[1]),int(min(x[2]+(x[7]==0),s.n))) if b[j-1] and (j<x[2] or x[7]==0)),None)
        if j is not None: ev.append((s.D[j],(x[4]/s.o[j]-1)*100,x))
    v=np.array([e[1] for e in ev]); best=[e[0] for e in sorted(ev,key=lambda e:-e[1])[:2]]
    b2=b.copy()
    for e in ev:
        if e[0] in best: b2[int(e[2][1])-1:int(e[2][2])]=False
    r2=s.run(e0,x0,bst=b2); y=yr(q); d=r-B
    rng=np.random.default_rng(1); R=[]
    for _ in range(1000):
        w=np.zeros(s.n,bool)
        for i in rng.choice(len(L),len(ev),replace=False): x=L[i]; a,c=int(x[1]),int(min(x[2],s.n-1)); w[rng.integers(a,max(a+1,c))-1]=True
        R.append(s.run(e0,x0,bst=w)[:2]-B[:2])
    R=np.array(R)
    print(f' N={N} 總和≥{th}: {r[0]:.1f}/{r[1]:.3f}/{r[2]:.1f} 差{d[0]:+.1f}/{d[1]:+.3f} 前{d[3]:+.1f}/{d[4]:+.3f} 後{d[5]:+.1f}/{d[6]:+.3f} 舊{(o-Bo)[0]:+.2f}/{(o-Bo)[1]:+.3f}｜{len(ev)}筆 加大後平均{v.mean():+.1f}% 勝{(v>0).mean():.0%} 去最好2筆{np.sort(v)[:-2].mean():+.1f}%；去最好2筆不加大 {r2[0]-B[0]:+.1f}/{r2[1]-B[1]:+.3f}｜隨機挑贏它 年化{np.mean(R[:,0]>=d[0]):.0%} 夏普{np.mean(R[:,1]>=d[1]):.0%}')
b=bst(8,6); print('   8天≥6 逐筆：',[(e[0],round(e[1],1)) for e in [( s.D[j],(x[4]/s.o[j]-1)*100) for x in L for j in [next((j for j in range(int(x[1]),int(min(x[2]+(x[7]==0),s.n))) if b[j-1]),None)] if j]])
print('   每年差',{k:round((v-yb[k])*100,1) for k,v in yr(s.run(e0,x0,bst=b,full=True)[1]).items()})
print('② 不抱 0050'); w0=np.zeros(s.n)
# 平常抱 0050 的日子
hd=np.zeros(s.n,bool); busy=np.zeros(s.n,bool)
for t in tb: busy[int(t[1]):int(min(t[2]+(t[7]==0),s.n))]=True
hd=(~busy)&(s.ew>0); hd[:s.i0]=False
for N,th in((5,.5),(5,.75),(6,.5),(6,.75),(8,.5),(8,.75),(10,.5),(20,.3)):
    T=(S_(z,N)+S_(zo,N))/2/N; bl=np.nan_to_num(T,nan=9.)<=-th; r,q,_=s.run(e0,x0,em=np.where(bl,0.,1.),full=True); d=r-B; J=np.flatnonzero(hd&np.r_[False,bl[:-1]]); K=np.flatnonzero(hd&~np.r_[False,bl[:-1]]); ep=1+int((np.diff(J)>5).sum()); x=s.er[J]*100; y=s.er[K]*100
    # 每一段的合計
    g=np.split(J,np.flatnonzero(np.diff(J)>5)+1); g=sorted([(s.D[a[0]],round(s.er[a].sum()*100,1),len(a)) for a in g],key=lambda v:v[1]); b2=bl.copy()
    for d0,_,_ in g[:2]: i=s.ix[d0]; b2[i-1:i+25]=False
    r2=s.run(e0,x0,em=np.where(b2,0.,1.)); tt=(x.mean()-y.mean())/np.sqrt(x.var()/len(x)+y.var()/len(y))
    print(f' N={N} 平均≤−{th}（兩個 z 總和相加 ≤ −{2*N*th:g}）: {r[0]:.1f}/{r[1]:.3f}/{r[2]:.1f} 差{d[0]:+.1f}/{d[1]:+.3f} 前{d[3]:+.1f}/{d[4]:+.3f} 後{d[5]:+.1f}/{d[6]:+.3f}｜擋掉 {len(J)} 天（{ep} 段）0050 每天平均 {x.mean():+.3f}%，其他 {len(K)} 天 {y.mean():+.3f}%，t={tt:.1f}；去最有利 2 段 {r2[0]-B[0]:+.1f}/{r2[1]-B[1]:+.3f}；最有利 {g[:3]}')
T=(S_(z,8)+S_(zo,8))/16; bl=np.nan_to_num(T,nan=9.)<=-.5; print('   每年差',{k:round((v-yb[k])*100,1) for k,v in yr(s.run(e0,x0,em=np.where(bl,0.,1.),full=True)[1]).items()})
for nm,Q in(('期貨',z),('選擇權',zo)):
    for N,th in((8,.5),(8,.3)):
        bl=np.nan_to_num(S_(Q,N)/N,nan=9.)<=-th; J=np.flatnonzero(hd&np.r_[False,bl[:-1]]); print('   只看',nm,N,th,len(J),'天',round(s.er[J].mean()*100,3))
c=s.run(e0,x0,bst=bst(8,6),em=np.where(np.nan_to_num(T,nan=9.)<=-.5,0.,1.)); print('①＋② 一起',c.round(2),'差',(c-B)[:2].round(3))
