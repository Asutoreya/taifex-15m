"""逐年：現行參數、81 組鄰近（真訊號）、100 種錯開日期的假訊號（同一套規則、環境）→ 哪些年靠環境、哪些年靠訊號、哪些年靠參數運氣。"""
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/ver/s1')
from acct import *
import collections
from multiprocessing import Pool
def yr(A):
    d=[a[0] for a in A]; r=daily(A); Y=collections.OrderedDict()
    for x,v in zip(d,r): Y.setdefault(x[:4],[]).append(v)
    return {y:(np.prod(1+np.array(v))-1)*100 for y,v in Y.items()},st3(A)
def nb_(p): z_,o_=(None,None) if p is None else zz(p); R_,tx,st0=bt('new',z_,o_); return yr(A2(R_,tx,st0))
CALN=[b['d'] for b in LBTX] if False else None
def fk(k):
    ds=sorted(set(ZT)|set(ZO)); ds=[d for d in ds if d>='2018-07-01']; R_,tx,st0=bt('new',shiftz(ZT,ds,k),shiftz(ZO,ds,k)); return yr(A2(R_,tx,st0))
if __name__=='__main__':
    with Pool(2) as P:
        N=P.map(nb_,[None]+NB,chunksize=4); n=len([d for d in set(ZT)|set(ZO) if d>='2018-07-01']); ks=[int(x) for x in np.linspace(40,n-40,100)]; F=P.map(fk,ks,chunksize=4)
    b=N[0]; ys=list(b[0]); print('年   現行   81 組鄰近中位（5%～95%）  現行贏過鄰近的比例 | 假訊號中位（5%～95%）  現行贏過假訊號的比例')
    for y in ys:
        a=np.array([x[0][y] for x in N[1:]]); f=np.array([x[0][y] for x in F]); print(f'{y} {b[0][y]:6.0f}%  {np.median(a):6.0f}% ({np.percentile(a,5):.0f}～{np.percentile(a,95):.0f})  {(b[0][y]>a).mean()*100:3.0f}% | {np.median(f):6.0f}% ({np.percentile(f,5):.0f}～{np.percentile(f,95):.0f})  {(b[0][y]>f).mean()*100:3.0f}%')
    a=np.array([x[1] for x in N[1:]]); f=np.array([x[1] for x in F]); print('整段：現行',np.round(b[1],2),'鄰近中位',np.round(np.median(a,0),2),'假訊號 中位',np.round(np.median(f,0),2),'95%',np.round(np.percentile(f,95,0),2)); print('鄰近贏過「假訊號中位」的比例',(a[:,1]>np.median(f[:,1])).mean(),'｜現行夏普在假訊號裡的 p',(f[:,1]>=b[1][1]).mean(),'｜鄰近中位夏普的 p',(f[:,1]>=np.median(a[:,1])).mean())
