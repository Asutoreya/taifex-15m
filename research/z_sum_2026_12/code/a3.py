"""A7 深入：空手時「總和太低就不抱 0050」。81 組鄰近、舊段、逐年、被擋掉的日子到底發生什麼。"""
from a1 import *
NN=(1,2,3,4,5,6,8,10,12,15,20); BB=(0.,.3,.5,.75,1.,1.25,1.5)
def one(a):
    seg,p=a; s=G_[seg]
    if seg=='new': z,zo=s.arr(zz(p)[0]),s.arr(zz(p)[1])
    else: z,zo=s.arr(zold(p)),np.full(s.n,np.nan)
    e0,x0=s.base(z,zo); b0=s.run(e0,x0); o=[]
    # 總和用沒縮放的 z（天數、視窗換，門檻不換）
    l,w,_,_=p; f=s.arr(zz((l,w,1.5,-1.5))[0]) if seg=='new' else s.arr(zold((l,w,1.5,-1.5))); g=s.arr(zz((l,w,1.5,-1.5))[1]) if seg=='new' else f
    for sr in SR:
        for N in NN:
            F=zroll(f,N)/N; Q=zroll(g,N)/N; T=F if sr=='期貨' else Q if sr=='選擇權' else (F+Q)/2
            for b in BB: o.append(s.run(e0,x0,em=np.where(np.nan_to_num(T,nan=9.)<=-b,0.,1.)))
    return b0,np.array(o)
G_={k:Seg(k) for k in('new','old')}
if __name__=='__main__':
    with Pool(4) as P: Rn=P.map(one,[('new',p) for p in NB]); Ro=P.map(one,[('old',p) for p in NB])
    KK=[(sr,N,b) for sr in SR for N in NN for b in BB]; ip=NB.index(P0)
    Dn=np.array([r[1]-r[0] for r in Rn]); Do=np.array([r[1]-r[0] for r in Ro])
    for sr in SR:
        print('##',sr,'空手時總和 ≤ −b×N 就不抱 0050：主參數夏普差（年化差）｜81 組夏普變好比例'+('｜舊段 81 組' if sr=='期貨' else ''))
        for N in NN: print(f' N={N:2d}',' | '.join(f'b{b}: {Dn[ip,i,1]:+.2f}({Dn[ip,i,0]:+.1f}) {np.mean(Dn[:,i,1]>1e-9):.0%}'+(f' 舊{np.mean(Do[:,i,1]>1e-9):.0%}({np.median(Do[:,i,1]):+.2f})' if sr=='期貨' else '') for b in BB for i in [KK.index((sr,N,b))]))
