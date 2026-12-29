"""② 不抱 0050 改成照實際 09:00 開盤換手（etf=2：前一晚的漲跌算在舊部位）。81 組鄰近、假訊號、舊段。"""
from a1 import *
from a2 import shift
G_={k:Seg(k) for k in('new','old')}; NN=(1,2,3,4,5,6,8,10,12,15,20); BB=(.3,.5,.75,1.,1.25,1.5); SRC2=('期貨','選擇權','合計')
def sig(f,g,sr,N,b): F=zroll(f,N)/N; Q=zroll(g,N)/N; T=F if sr=='期貨' else Q if sr=='選擇權' else (F+Q)/2; return np.where(np.nan_to_num(T,nan=9.)<=-b,0.,1.)
KK=[(sr,N,b) for sr in SRC2 for N in NN for b in BB]
def one(a):
    seg,p=a; s=G_[seg]; l,w,_,_=p
    if seg=='new': z,zo=s.arr(zz(p)[0]),s.arr(zz(p)[1]); f,g=(s.arr(q) for q in zz((l,w,1.5,-1.5)))
    else: z,zo=s.arr(zold(p)),np.full(s.n,np.nan); f=g=s.arr(zold((l,w,1.5,-1.5)))
    e0,x0=s.base(z,zo); b0=s.run(e0,x0,etf=2.); return np.array([s.run(e0,x0,etf=2.,em=sig(f,g,*k))-b0 for k in KK])
def nul(k):
    s=G_['new']; z,zo=s.arr(ZT),s.arr(ZO); e0,x0=s.base(z,zo); b0=s.run(e0,x0,etf=2.); f,g=(z,zo) if not k else (shift(s,z,k),shift(s,zo,k)); return np.array([s.run(e0,x0,etf=2.,em=sig(f,g,*q))-b0 for q in KK])
if __name__=='__main__':
    s=G_['new']; e0,x0=s.base(s.arr(ZT),s.arr(ZO)); print('現行（0050 照開盤換手）',s.run(e0,x0,etf=2.).round(2),'原本口徑',s.run(e0,x0).round(2))
    n=int((~np.isnan(s.arr(ZT))).sum())
    with Pool(4) as P: A=np.array(P.map(one,[('new',p) for p in NB])); O=np.array(P.map(one,[('old',p) for p in NB])); F=np.array(P.map(nul,[int(k) for k in np.linspace(60,n-60,300)],chunksize=10))
    T=nul(0); ip=NB.index(P0); assert np.allclose(T,A[ip])
    ok=lambda D:np.where((D[...,0]>=0)&(D[...,4]>=0)&(D[...,6]>=0),D[...,1],-9.); tb=ok(T).max(); fb=ok(F).max(1); c=(ok(T)>=.03).sum(); cf=(ok(F)>=.03).sum(1)
    print(f'整類 {len(KK)} 種：真的最好 {tb:+.3f} {KK[ok(T).argmax()]}，假的最好中位 {np.median(fb):+.3f} 追上 {np.mean(fb>=tb):.0%}；過前三關 {c}，假的中位 {np.median(cf):.0f} 追上 {np.mean(cf>=c):.0%}；整類中位 {np.median(T[:,1]):+.3f} 假的 {np.median(F[:,:,1]):+.3f} 追上 {np.mean(np.median(F[:,:,1],1)>=np.median(T[:,1])):.0%}')
    for sr in SRC2:
        print('##',sr,'夏普差/年化差（前段夏普差/後段）81組變好｜每格假訊號追上'+('｜舊段81組' if sr=='期貨' else ''))
        for N in NN: print(f' N={N:2d}',' | '.join(f'≤−{b:g}: {T[i,1]:+.2f}/{T[i,0]:+.1f}({T[i,4]:+.2f}/{T[i,6]:+.2f}) {np.mean(A[:,i,1]>1e-9):.0%} 假{np.mean(F[:,i,1]>=T[i,1]):.0%}'+(f' 舊{np.mean(O[:,i,1]>1e-9):.0%}({np.median(O[:,i,1]):+.2f})' if sr=='期貨' else '') for b in BB for i in [KK.index((sr,N,b))]))
