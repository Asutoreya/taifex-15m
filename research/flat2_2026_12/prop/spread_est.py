"""用逐筆成交價估每個商品的有效價差：每月抽 1 天；只看當天成交量最大的月份。
bounce＝連續兩筆價格不同時的平均跳動（一來一回＝買賣價差的下限）；roll＝2*sqrt(-cov)。單位：% of price。"""
import zipfile,io,glob,os,sys,numpy as np,pandas as pd
from multiprocessing import Pool
SRC='/home/user/thstarshine/taifex-crawler/data'; OUT='/tmp/claude-0/s/639170154110/scratchpad/prop/cache/'
def one(p):
    try:
        z=zipfile.ZipFile(p); b=b''.join(z.read(i) for i in z.infolist() if i.filename.lower().endswith(('.rpt','.csv','.txt')))
        x=pd.read_csv(io.BytesIO(b),header=None,skiprows=1,usecols=[0,1,2,3,4,5],dtype=str,encoding='big5',encoding_errors='replace',on_bad_lines='skip',engine='c')
    except Exception as e: return []
    x.columns=['d','p','c','t','px','v']; x['c']=x.c.str.strip(); x['p']=x.p.str.strip(); x=x[x.c.str.fullmatch(r'\d{6}',na=False)]
    x['px']=pd.to_numeric(x.px,errors='coerce'); x['v']=pd.to_numeric(x.v,errors='coerce').fillna(0)//2; x['t']=pd.to_numeric(x.t.str.strip().str[:6],errors='coerce'); x=x.dropna(subset=['px','t']); x=x[x.px>0]
    day=os.path.basename(p)[6:16].replace('_','-'); out=[]
    for k,g in x.groupby('p',sort=False):
        vv=g.groupby('c').v.sum(); g=g[g.c==vv.idxmax()]
        for s in ('d','n'):
            if s=='d': q=g[(g.t>=84500)&(g.t<=134500)]
            else: q=g[(g.t>=143000)|(g.t<60000)]
            n=len(q)
            if n<20: continue
            px=q.px.values; dp=np.diff(px); nz=dp[dp!=0]
            if len(nz)<5: continue
            # 反向跳動（買賣來回）：這次和上次非零變化方向相反
            rev=np.abs(nz[1:])[np.sign(nz[1:])!=np.sign(nz[:-1])]; cv=np.cov(dp[1:],dp[:-1])[0,1]
            out.append((day,k,s,n,q.v.sum(),np.median(px),np.min(np.abs(nz)),np.median(rev) if len(rev) else np.nan,rev.mean() if len(rev) else np.nan,2*np.sqrt(-cv) if cv<0 else 0.))
    return out
if __name__=='__main__':
    F=sorted(glob.glob(SRC+'/Daily_*.zip')); m={}
    for f in F: m.setdefault(os.path.basename(f)[6:13],[]).append(f)
    L=[v[min(9,len(v)-1)] for k,v in sorted(m.items()) if len(v)>5]
    with Pool(2) as pl: R=[y for x in pl.imap_unordered(one,L) for y in x]
    d=pd.DataFrame(R,columns=['date','prod','ses','ntr','vol','px','tick','rev_med','rev_mean','roll']); d.to_pickle(OUT+'spread.pkl'); print(len(L),'天',len(d))
