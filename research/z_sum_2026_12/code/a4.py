"""A3 深入：抱多單途中總和高就加大 ×1.5（隔天開盤、每筆一次、總槓桿最多 3 倍）。81 組鄰近；和「每筆都加同樣平均倍數」比。"""
from a1 import *
G_={k:Seg(k) for k in('new','old')}; NN=(1,3,4,5,6,8,10,15,20); AA=(.3,.5,.75,1.,1.25,1.5,2.)
def same(s,e0,x0,tgt):
    b=s.run(e0,x0); e=s.lastx; k=tgt/e
    for _ in range(3): r=s.run(e0,x0,allm=k); k*=tgt/s.lastx
    return s.run(e0,x0,allm=k),k
def one(a):
    seg,p=a; s=G_[seg]; l,w,_,_=p
    if seg=='new': z,zo=s.arr(zz(p)[0]),s.arr(zz(p)[1]); f,g=(s.arr(q) for q in zz((l,w,1.5,-1.5)))
    else: z,zo=s.arr(zold(p)),np.full(s.n,np.nan); f=g=s.arr(zold((l,w,1.5,-1.5)))
    e0,x0=s.base(z,zo); b0=s.run(e0,x0); o=[]
    for sr in(SR if seg=='new' else SR[:1]):
        for N in NN:
            F=zroll(f,N)/N; Q=zroll(g,N)/N; T=F if sr=='期貨' else Q if sr=='選擇權' else (F+Q)/2
            for a_ in AA:
                r=s.run(e0,x0,bst=np.nan_to_num(T,nan=-9.)>=a_); q,k=same(s,e0,x0,s.lastx); o.append(np.r_[r-b0,r-q,k])
    return np.array(o)
if __name__=='__main__':
    with Pool(4) as P: A=np.array(P.map(one,[('new',p) for p in NB])); O=np.array(P.map(one,[('old',p) for p in NB]))
    ip=NB.index(P0); KK=[(sr,N,a) for sr in SR for N in NN for a in AA]
    for sr in SR:
        print('##',sr,'每格：主參數 夏普差／年化差／平均倍數｜81組 贏現行 贏同平均倍數（夏普）'+('｜舊段 贏現行 贏同平均' if sr=='期貨' else ''))
        for N in NN: print(f' N={N:2d}',' | '.join(f'≥{a:g}: {A[ip,i,1]:+.3f}/{A[ip,i,0]:+.1f}/{A[ip,i,16]:.2f} {np.mean(A[:,i,1]>0):.0%} {np.mean(A[:,i,9]>0):.0%}'+(f' 舊{np.mean(O[:,i,1]>0):.0%} {np.mean(O[:,i,9]>0):.0%}' if sr=='期貨' else '') for a in AA for i in [KK.index((sr,N,a))]))
