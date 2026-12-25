"""小帳戶倍數 1.5／1.25／1.0 的取捨：81 組鄰近＋大跳空，5 年內碰 −35% 的機率和年化中位（縮小部位＝可選）。"""
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/ver/s1')
from mc35 import *
def one2(a):
    p,k,mx=a; swing.SMALL_K,swing.SMALL_MAX=k,mx; z_,o_=zz(p); R_,tx,_=rules(start=S0,end=S1,small=True,ZT=z_,ZO=o_); A=A2(R_,tx,S0); r=daily(A); C={b['d']:b['c'] for b in tx}
    return r,np.array([max(0.,x[2]*10*C[x[0]]/(x[1]*4e9)) for x in A])
if __name__=='__main__':
    for k,mx in ((1.5,3.75),(1.5,3.0),(1.25,3.1),(1.0,3.0)):
        with Pool(2) as P: X=P.map(one2,[(p,k,mx) for p in NB],chunksize=6)
        d=np.array([[(np.prod(1+x[0])**(252/len(x[0]))-1)*100,mdd(x[0])] for x in X]); rng=np.random.default_rng(11); a=mc(X,rng,n=81000); b=mc(X,rng,n=81000,lam=5/8.4)
        print(f'×{k}、最多 {mx} 倍：81 組真實路徑 年化中位 {np.median(d[:,0]):.0f}% 回檔中位 {np.median(d[:,1]):.0f}%｜重抽 5 年碰 −35%：{a[0]:.0f}%，加大跳空 {b[0]:.0f}%（年化中位 {b[1]:.0f}%、回檔中位 {b[2]:.0f}%）',flush=True)
