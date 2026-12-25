"""所有個股期貨（不挑商品，避免用未來成交量選股）：每天每個商品近兩個月份的日盤開、收、量、10:00 價。"""
import numpy as np,glob,re,os,pandas as pd
from multiprocessing import Pool
W='/tmp/claude-0/s/639170154110/scratchpad/w/'; F=sorted(glob.glob(W+'all1m/*.npz')); OUT='/tmp/claude-0/s/639170154110/scratchpad/prop/cache/'
IDXP=set('TX MTX TE TF XIF T5F GTF ZEF ZFF UDF SPF UNF UKF TJF GDF TGF BRF RTF RHF XEF XJF XBF XAF SOF SHF BTF E4F F1F TX1 MSF M1F GBF CPF TMF'.split())
def one(f):
    z=np.load(f); c=[str(x) for x in z['code']]; p=z['p']; key=z['key']; con=z['con']; o,h,l,cl,v=(z[k] for k in 'ohlcv'); d=os.path.basename(f)[:10]; out=[]
    ok=np.array([(len(x)==3 and x not in IDXP and x[2] in 'F' and x[:2].isalnum()) for x in c]); m=ok[p]&(key>500)&(key<=826); p,key,con,o,h,l,cl,v=(x[m] for x in (p,key,con,o,h,l,cl,v)); g=p.astype(np.int64)*1000000+con; cut=np.flatnonzero(np.diff(g))+1; a=np.r_[0,cut]; e=np.r_[cut,len(g)]
    for i,j in zip(a,e):
        if j<=i: continue
        t=np.searchsorted(key[i:j],601)-1; out.append((d,c[p[i]],int(con[i]),float(o[i]),float(h[i:j].max()),float(l[i:j].min()),float(cl[j-1]),int(v[i:j].sum()),float(cl[i+t]) if t>=0 else np.nan))
    return out
if __name__=='__main__':
    with Pool(2) as pl: R=[y for x in pl.imap(one,F,chunksize=16) for y in x]
    D=pd.DataFrame(R,columns=['d','k','con','o','h','l','c','v','p10']); D.to_pickle(OUT+'ssf_all.pkl'); print(len(D),D.k.nunique(),D.d.min(),D.d.max())
