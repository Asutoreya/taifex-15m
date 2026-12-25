"""−35% 暫停線的辨識力（同一套重抽）：訊號有效（81 組鄰近）vs 訊號沒用（60 種錯開日期），標準／1.5 倍，有沒有加大跳空。"""
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/ver/s1')
from mc35 import *
DSX=[d for d in sorted(set(ZT)|set(ZO)) if d>='2018-07-01']
def fk(a):
    k,small=a; R_,tx,_=rules(start=S0,end=S1,small=small,ZT=shiftz(ZT,DSX,k),ZO=shiftz(ZO,DSX,k)); A=A2(R_,tx,S0); r=daily(A); C={b['d']:b['c'] for b in tx}
    return r,np.array([max(0.,x[2]*10*C[x[0]]/(x[1]*4e9)) for x in A])
if __name__=='__main__':
    ks=[int(x) for x in np.linspace(40,len(DSX)-40,60)]
    for small in(False,True):
        with Pool(2) as P: X=P.map(one,[(p,small) for p in NB],chunksize=6); F=P.map(fk,[(k,small) for k in ks],chunksize=6)
        rng=np.random.default_rng(12); a=[mc(q,rng,n=80000,lam=l)[0] for q in(X,F) for l in(0,5/8.4)]; print('1.5 倍' if small else '標準',f'5 年內碰 −35%：訊號有效 {a[0]:.0f}%（加大跳空 {a[1]:.0f}%）｜訊號沒用 {a[2]:.0f}%（加大跳空 {a[3]:.0f}%）→ 碰到時「訊號沒用」的證據倍數 {a[2]/max(a[0],.1):.1f}（{a[3]/a[1]:.1f}）',flush=True)
