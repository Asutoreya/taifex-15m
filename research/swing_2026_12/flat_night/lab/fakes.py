"""假訊號世界 2000～2026：外資 z 用 2018 後的 40 天區塊重抽，台指、美股、停損、濾網都是真的。存每天報酬、狀態。"""
import sys; sys.path.insert(0,'/home/claude/work/repo/research/swing_2026_12/regime')
from base import *
import pickle, numpy as np
def one(seed,start='2000-01-04',blk=40):
    rng=np.random.default_rng(seed); pick=[]
    while len(pick)<len(FN): s=rng.integers(0,len(CAL)-blk); pick+=CAL[s:s+blk]
    m=dict(zip(FN,pick)); g=lambda Z:{d:Z[q] for d,q in m.items() if q in Z}
    R_=HL.run(TXS,g(ZT),g(ZO),FLL,g(DAY1),start); eq=HL.rets(HL.equity(TXS,R_,ESL,start)); eq0=HL.rets(HL.equity(TXS,R_,ESL,start,etf=None))
    live0,S.LIVE_START=S.LIVE_START,start
    sysm=[(R_['txL'][0],R_['txL'][1]),(None,[r if r['exitDate'] else {**r,'exitDate':'9999','why':''} for r in R_['runs']])]; path=dict(S.sleeve_path(ESL,sysm,TXS)); S.LIVE_START=live0
    ds=sorted(eq); busy=busyfast(sysm,ds); st=np.array([2 if b else (1 if path.get(d,0)>0 else 0) for d,b in zip(ds,busy)],np.int8)     # 0 完全空手、1 抱0050、2 有台指
    return ds,np.array([eq[d] for d in ds],np.float32),np.array([eq0[d] for d in ds],np.float32),st
def busyfast(sysm,ds):
    out=np.zeros(len(ds),bool)
    for pos,tr in sysm:
        L=list(tr)+([dict(pos,exitDate='9999',why='')] if pos else [])
        for t in L:
            a=bisect.bisect_left(ds,t['entryDate']); b=bisect.bisect_left(ds,t['exitDate']) if t['exitDate']!='9999' else len(ds)
            if '停損' in (t.get('why') or ''): b+=1
            out[a:b]=True
    return out
if __name__=='__main__':
    from multiprocessing import Pool
    with Pool(2) as p: F=p.map(one,range(100),chunksize=5)
    pickle.dump(F,open('/home/claude/work/lab/fakes.pkl','wb')); f=np.array([[(x[3]==k).mean() for k in(0,1,2)] for x in F]); print(len(F),F[0][0][0],F[0][0][-1],'狀態比例 空手/0050/台指',f.mean(0).round(3))
    print('年化中位 %.1f 回檔中位 %.1f'%(np.median([cagr(x[1]) for x in F]),np.median([mdd(x[1]) for x in F])))
