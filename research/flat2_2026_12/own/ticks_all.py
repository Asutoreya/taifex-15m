"""期交所逐筆 zip → 全部期貨商品的 1 分K（每個商品取最近兩個月份）。時間＝那一分鐘的結束；夜盤 15:00～05:00 → key −539～300，日盤 08:45 → 526～。"""
import sys,os,zipfile,glob,io,time
import numpy as np, pandas as pd
from multiprocessing import Pool
SRC='/home/user/thstarshine/taifex-crawler/data'; OUT='/tmp/claude-0/s/639170154110/scratchpad/w/all1m'; os.makedirs(OUT,exist_ok=True)
def one(p):
    d=os.path.basename(p)[6:16].replace('_','-'); o=f'{OUT}/{d}.npz'
    if os.path.exists(o): return d,'有'
    try:
        z=zipfile.ZipFile(p); b=b''.join(z.read(i) for i in z.infolist() if i.filename.lower().endswith(('.rpt','.csv','.txt')))
    except Exception as e: return d,'壞檔 '+repr(e)[:60]
    try:
        x=pd.read_csv(io.BytesIO(b),header=None,skiprows=1,usecols=[0,1,2,3,4,5],dtype=str,encoding='big5',encoding_errors='replace',on_bad_lines='skip',engine='c')
    except Exception as e: return d,'讀不到 '+repr(e)[:80]
    x.columns=['d','p','c','t','px','v']; x['c']=x.c.str.strip(); x['p']=x.p.str.strip()
    x=x[x.c.str.fullmatch(r'\d{6}',na=False)]
    if len(x)==0: return d,'空'
    px=pd.to_numeric(x.px,errors='coerce').to_numpy(); v=pd.to_numeric(x.v,errors='coerce').fillna(0).to_numpy()//2; t=x.t.str.strip().str[:6]; t=pd.to_numeric(t,errors='coerce').to_numpy()
    ok=np.isfinite(px)&(px>0)&np.isfinite(t); x=x[ok]; px=px[ok]; v=v[ok].astype(np.int64); t=t[ok].astype(np.int64)
    mins=(t//10000)*60+t//100%100; night=(mins>=870)|(mins<360); key=np.where(night&(mins>=870),mins-1440,mins)
    code,pi=np.unique(x.p.to_numpy().astype('U4'),return_inverse=True); con=x.c.to_numpy().astype(np.int64)
    seq=np.arange(len(px)); o_=np.lexsort((seq,key,con,pi)); pi,con,key,px,v=pi[o_],con[o_],key[o_],px[o_],v[o_]
    # 每個商品只留最近兩個月份
    g=pi.astype(np.int64)*1000000+con; u,first=np.unique(g,return_index=True); up=u//1000000; keep=np.zeros(len(u),bool)
    for q in np.unique(up): i=np.flatnonzero(up==q)[:2]; keep[i]=True
    k=np.isin(g,u[keep]); pi,con,key,px,v,g=pi[k],con[k],key[k],px[k],v[k],g[k]
    gk=g*4000+(key+1000); cut=np.flatnonzero(np.diff(gk))+1; a=np.r_[0,cut]; e=np.r_[cut,len(gk)]-1
    np.savez(o,code=code,p=pi[a].astype(np.int16),con=con[a].astype(np.int32),key=(key[a]+1).astype(np.int16),o=px[a].astype(np.float32),h=np.maximum.reduceat(px,a).astype(np.float32),l=np.minimum.reduceat(px,a).astype(np.float32),c=px[e].astype(np.float32),v=np.add.reduceat(v,a).astype(np.int32))
    return d,'ok'
if __name__=='__main__':
    fs=sorted(glob.glob(SRC+'/Daily_*.zip')); r=[]; t0=time.time()
    if len(sys.argv)>1: fs=fs[::int(sys.argv[1])]
    with Pool(int(os.environ.get('NP','3'))) as pl:
        for i,x in enumerate(pl.imap_unordered(one,fs,chunksize=4)):
            r.append(x)
            if i%200==199: print(i+1,round(time.time()-t0),'s',flush=True)
    print(len(r),'壞',[x for x in r if x[1] not in('ok','有')][:30],round(time.time()-t0),'s')
