"""①②的誠實估計：每年只用以前的資料在整類裡挑一格，做那一年；0050 照開盤換手。"""
from w1 import *
from zs import Seg
s,z,zo=ys('new'); e0,x0=s.base(z,zo); run=lambda **k:s.run(e0,x0,etf=2.,**k); B=run()
def T(sr,N): F=zroll(z,N)/N; Q=zroll(zo,N)/N; return F if sr=='期貨' else Q if sr=='選擇權' else (F+Q)/2
P7=[(sr,N,b) for sr in SR for N in N_ for b in(.3,.5,.75,1.,1.25,1.5)]; O7=np.array([run(em=np.where(np.nan_to_num(T(sr,N),nan=9.)<=-b,0.,1.)) for sr,N,b in P7])
P3=[(sr,N,a) for sr in SR for N in N_ for a in(.5,.75,1.,1.25,1.5,2.)]; O3=np.array([run(bst=np.nan_to_num(T(sr,N),nan=-9.)>=a) for sr,N,a in P3])
P1=[(sr,N,a) for sr in SR for N in N_ for a in(.5,.75,1.,1.25,1.5,2.)]; O1=np.array([s.run(e0|((np.nan_to_num(T(sr,N),nan=-9.)>=a)&~x0),x0,etf=2.) for sr,N,a in P1])
f=lambda o:f'{ann(o.sum(0)):.1f}%/{shp(o.sum(0)):.2f}'; F=3; print('2021～2026 現行',f(B[F:]),[round(ann(v)) for v in B[F:]])
for nm,P,O in(('②不抱0050',P7,O7),('①途中加大',P3,O3),('多一個進場',P1,O1)):
    for top in(1,10):
        r,pk=wf(O,F,'sh',top); print(nm,f'挑前{top}',f(r),'每年差',[round(float(ann(a)-ann(b)),1) for a,b in zip(r,B[F:])],[P[i] for i in pk] if top==1 else '')
    print('   整類平均（不挑）',f(O.mean(0)[F:]),'全期',f(O.mean(0)),'現行全期',f(B))
