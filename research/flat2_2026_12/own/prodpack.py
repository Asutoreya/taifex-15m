"""all1m → 每個商品一個檔（pack/p_商品.npz）：每天選成交量最大的月份；日序 d、分鐘 key、o h l c v、合約 con；另存每天每個月份的日盤收盤（算跳空用）。"""
import numpy as np,glob,json,sys,os
from multiprocessing import Pool
W='/tmp/claude-0/s/639170154110/scratchpad/w/'; F=sorted(glob.glob(W+'all1m/*.npz')); DT=[f[-14:-4] for f in F]
PR=json.load(open(W+'prod.json')); 
def tot(k,a='2015',b='2023'): return sum(v for y,v in PR[k]['v'].items() if a<=y<=b)
IDXP=['TX','MTX','TE','TF','XIF','T5F','GTF','ZEF','ZFF','UDF','SPF','UNF','UKF','TJF','GDF','TGF','BRF','RTF','RHF','XEF','XJF','XBF','XAF','SOF','SHF','BTF','E4F','F1F']
def main(j):
    lst,part=j; R={k:[] for k in lst}; L={k:[] for k in lst}
    for di,f in enumerate(F):
        z=np.load(f); c=list(z['code']); p=z['p']; A={q:z[q] for q in ('con','key','o','h','l','c','v')}
        for k in lst:
            if k not in c: continue
            m=np.flatnonzero(p==c.index(k)); 
            if len(m)==0: continue
            con=A['con'][m]; v=A['v'][m]; u=np.unique(con); vv=[v[con==q].sum() for q in u]; b=u[int(np.argmax(vv))]
            for q in u:
                w=m[(con==q)&(A['key'][m]>500)]
                if len(w): L[k].append((di,q,A['c'][w[-1]],A['o'][w[0]],A['v'][w].sum()))
            w=m[con==b]; R[k].append(np.c_[np.full(len(w),di),A['key'][w],A['o'][w],A['h'][w],A['l'][w],A['c'][w],A['v'][w],np.full(len(w),b)])
    for k in lst:
        if not R[k]: continue
        a=np.vstack(R[k]); np.savez_compressed(W+f'pack/p_{k}.npz',d=a[:,0].astype(np.int32),key=a[:,1].astype(np.int16),o=a[:,2].astype(np.float32),h=a[:,3].astype(np.float32),l=a[:,4].astype(np.float32),c=a[:,5].astype(np.float32),v=a[:,6].astype(np.int32),con=a[:,7].astype(np.int32),dates=np.array(DT),dc=np.array(L[k],float))
    return len(lst)
if __name__=='__main__':
    ssf=[k for k in PR if k not in IDXP and len(k)==3 and k.endswith('F')]; ssf=sorted(ssf,key=lambda k:-tot(k))[:80]; IX=[k for k in IDXP if k in PR]
    J=[(IX,0),(ssf[0:40],1),(ssf[40:80],2)]
    with Pool(3) as p: print(p.map(main,J)); print(ssf)
