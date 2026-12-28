"""A2 訊號沒用（2000～2026 假訊號）與訊號只剩一半（2018～2026，每 40 天有一半機率換成假的）的世界：看 3～7 天各一份。含約略成本：每次台指進出 0.03%×槓桿已由 account 之外忽略（和先前 fakes3 相同）。"""
from a1 import *
Zt={l:zc(OLD,l,60) for l in range(3,8)}; Zo={l:zc(ORR,l,60) for l in range(3,8)}; N26=[b['d'] for b in T2 if S0<=b['d']<=END]
def world(tx,es,fl,m,start,dend=None):
    g=lambda Z:{d:Z[q] for d,q in m.items() if q in Z}; o=[]
    for l in range(3,8): o.append(np.array(list(HL.rets(HL.equity(tx,HL.run(tx,g(Zt[l]),g(Zo[l]),fl,g(DAY1),start),es,start)).values()),np.float32))
    return np.array(o)
def job(a):
    kind,seed=a; rng=np.random.default_rng(seed+(0 if kind=='dead' else 5000)); blk=40
    if kind=='dead':
        pick=[]
        while len(pick)<len(FN): s=rng.integers(0,len(CAL)-blk); pick+=CAL[s:s+blk]
        return kind,world(TXS,ESL,FLL,dict(zip(FN,pick)),'2000-01-04')
    p={'half':.5,'q1':.25,'alive':1.}[kind]; tx=[b for b in T2 if b['d']<=END]; m={}; ds=[b['d'] for b in tx if b['d']>='2018-08-01']; i=0
    while i<len(ds):
        s=rng.integers(0,len(CAL)-blk); real_=rng.random()<p
        for j in range(blk):
            if i+j<len(ds): m[ds[i+j]]=ds[i+j] if real_ else CAL[s+j]
        i+=blk
    return kind,world(tx,ES,FL,m,S0)
if __name__=='__main__':
    J=[('alive',0)]+[('half',i) for i in range(120)]+[('q1',i) for i in range(120)]+[('dead',i) for i in range(120)]
    with Pool(4) as P: R=P.map(job,J,chunksize=5)
    pickle.dump(R,open('/tmp/w/a2.pkl','wb')); print(len(R))
