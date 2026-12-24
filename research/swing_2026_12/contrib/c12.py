"""頁面要寫的一行：40 萬照規則 vs 低於 100 萬 ×1.5（最多 3.75 倍），不投入，2018/8～2026/12，今天的指數級距（和頁面同口徑）；81 組鄰近參數中位。"""
import os; os.environ['CAPK']='3.75'
from c9 import *
import json
M=10*36915/10700; H=4000
def st_(E,r): v=np.cumprod(1+r); y=len(r)/252; return E[-1]/1e4,(v[-1]**(1/y)-1)*100,r.mean()/r.std(ddof=1)*252**.5,(v/np.maximum.accumulate(np.r_[1.,v])[1:]-1).min()*100
F={'照規則':lambda w:1.,'<100萬 ×1.5':lambda w:1.5 if w<1e6 else 1.}
def job(p):
    z,o=(ZT,ZO) if p is None else zz(p); RK={}
    for k in (1.,1.5): RK[k],tx=rk(k,z,o)
    return p,{n:st_(*(lambda E,P,r:(E,r))(*acct(RK,tx,4e5,M,EST,H,f,add=0))) for n,f in F.items()}
if __name__=='__main__':
    with Pool(2) as P: R0=dict(P.map(job,[None]+NB,chunksize=4))
    d=json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','page_data.json'))); print('頁面',d['s'],d['asof'])
    for n in F: a=R0[None][n]; q=np.array([R0[p][n] for p in NB]); print('%-12s 40 萬變 %.0f 萬 年化%.1f%% 夏普%.2f 回檔%.1f%% ｜81 組 年化中位%.1f 回檔中位%.1f 最差5%%%.1f'%((n,)+a+(np.median(q[:,1]),np.median(q[:,3]),np.percentile(q[:,3],5))))
