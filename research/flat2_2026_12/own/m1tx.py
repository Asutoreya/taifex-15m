"""all1m（全部商品）→ tick2m1.py 的 TX 格式（m1/日期.npy：契約、分鐘、o h l c v）"""
import numpy as np,glob,os
from multiprocessing import Pool
W='/tmp/claude-0/s/639170154110/scratchpad/w/'
def one(f):
    d=os.path.basename(f)[:10]; o=W+f'tech/m1/{d}.npy'
    if os.path.exists(o): return 0
    z=np.load(f); c=z['code']; i=np.flatnonzero(c=='TX')
    if len(i)==0: return 1
    m=z['p']==i[0]; np.save(o,np.c_[z['con'][m],z['key'][m],z['o'][m],z['h'][m],z['l'][m],z['c'][m],z['v'][m]].astype(np.float64)); return 0
if __name__=='__main__':
    with Pool(2) as p: r=p.map(one,sorted(glob.glob(W+'all1m/*.npz')))
    print(len(r),sum(r))
