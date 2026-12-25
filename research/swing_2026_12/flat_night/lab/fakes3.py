"""假訊號世界裡：單一 z 天數 vs 4／5／6 天各 1/3；再加上避險三腳。看回檔和碰到 −35% 的比例。"""
import sys; sys.path.insert(0,'/home/claude/work/repo/research/swing_2026_12/regime')
from base import *
import pickle
Zt={l:zc(OLD,l,60) for l in(3,4,5,6,7)}; Zo={l:zc(ORR,l,60) for l in(3,4,5,6,7)}
def one(seed,start='2000-01-04',blk=40):
    rng=np.random.default_rng(seed); pick=[]
    while len(pick)<len(FN): s=rng.integers(0,len(CAL)-blk); pick+=CAL[s:s+blk]
    m=dict(zip(FN,pick)); g=lambda Z:{d:Z[q] for d,q in m.items() if q in Z}; out={}
    for l in(3,4,5,6,7):
        R_=HL.run(TXS,g(Zt[l]),g(Zo[l]),FLL,g(DAY1),start); eq=HL.rets(HL.equity(TXS,R_,ESL,start)); ds=sorted(eq); out[l]=np.array([eq[d] for d in ds],np.float32)
    return out
if __name__=='__main__':
    from multiprocessing import Pool
    with Pool(2) as p: F=p.map(one,range(60),chunksize=5)
    pickle.dump(F,open('/home/claude/work/lab/fakes3.pkl','wb')); print(len(F),len(F[0][5]))
