"""提案共用：把期交所各商品 1 分K（pack/p_*.npz，2011～2023/3）攤成 [日, 分鐘]；下一筆真的有成交的價格；ATR；和台指規則狀態對齊。"""
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/w')
from px import *
from px import _dense
from numba import njit
P0='/tmp/claude-0/s/639170154110/scratchpad/prop/'; CA=P0+'cache/'; os.makedirs(CA,exist_ok=True)
def bfill_open(O,V,C):
    """每一欄 j：第 j 分鐘以後（含）第一筆成交的開盤價與欄位（同一盤）；沒有＝nan／-1。"""
    nd,n=O.shape; B=np.full((nd,n),np.nan); J=np.full((nd,n),-1,np.int32); b=np.full(nd,np.nan); jj=np.full(nd,-1,np.int32)
    for j in range(n-1,-1,-1):
        m=V[:,j]>0; b=np.where(m,O[:,j],b); jj=np.where(m,j,jj); B[:,j]=b; J[:,j]=jj
    return B,J
EXT={'TJF','TGF','GDF','RTF','RHF','XEF','XJF','XBF','XAF'}   # 日盤到 16:15、夜盤 17:25 起
class Prod: pass
def prod(k,f32=True):
    fn=CA+f'd_{k}.npz'
    if os.path.exists(fn): z=np.load(fn,allow_pickle=False); q=Prod(); [setattr(q,a,z[a]) for a in z.files]; q.name=k; return q
    z=np.load(PK+f'p_{k}.npz',allow_pickle=False); D=[str(x) for x in z['dates']]; d=z['d'].astype(int); key=z['key'].astype(int); v=z['v'].astype(float); o,h,l,c=(z[x].astype(float) for x in 'ohlc'); con=z['con']
    if k in EXT: g=~((key<=300)&(key<-400)); d,key,v,o,h,l,c,con=(x[g] for x in (d,key,v,o,h,l,c,con))   # 14:30～16:15 是當天日盤延長時段（17:25 才是夜盤），不能當成夜盤
    # 對到 px 的日期索引（ND 列）
    mp=np.array([DIX.get(x,-1) for x in D]); r=mp[d]; key=np.where(key==826,825,key); key=np.where(key==301,300,key)
    out={}
    for nm,k0,n in (('d',526,300),('n',-539,840)):
        m=(r>=0)&(key>=k0)&(key<k0+n); rr,kk=r[m],key[m]; 
        # 同一分鐘可能兩筆（收盤那一秒併進最後一分鐘）
        g=rr*4000+(kk+1000); s=np.argsort(g,kind='stable'); g=g[s]; cut=np.flatnonzero(np.diff(g))+1; a=np.r_[0,cut]; e=np.r_[cut,len(g)]-1
        if len(g)==0: 
            for x in 'ohlcv': out[nm+x.upper()]=np.full((ND,n),np.nan)
            continue
        oo,hh,ll,cc,vv=(x[m][s] for x in (o,h,l,c,v)); O,H,L,C,V=_dense(rr[s][a],kk[s][a],oo[a],np.maximum.reduceat(hh,a),np.minimum.reduceat(ll,a),cc[e],np.add.reduceat(vv,a),ND,k0,n)
        for x,y in zip('OHLCV',(O,H,L,C,V)): out[nm+x]=y
    cn=np.full(ND,-1); cn[r[r>=0]]=con[r>=0]; out['con']=cn
    # 同合約的前一天日盤收盤、開盤
    dc=z['dc']; T={}
    for a in dc: 
        i=mp[int(a[0])]
        if i>=0: T[(i,int(a[1]))]=(a[2],a[3])
    pc=np.full(ND,np.nan); days=sorted({i for i,_ in T})
    prev={}; last=None
    for i in days: prev[i]=last; last=i
    for i in days:
        if cn[i]>0 and prev[i] is not None: 
            t=T.get((prev[i],cn[i])); pc[i]=t[0] if t else np.nan
    out['PC0']=pc                                    # 前一個交易日日盤收盤（同一合約）
    f=np.full(ND,np.nan); fj=np.full(ND,-1); dV=out['dV']; 
    for i in range(ND):
        j=np.flatnonzero(dV[i]>0)
        if len(j): f[i]=out['dO'][i,j[0]]; fj[i]=j[0]
    out['OP']=f; out['OPJ']=fj
    lc=out['dC'][np.arange(ND),LASTD]; out['CL']=lc
    with np.errstate(all='ignore'):
        import warnings; warnings.filterwarnings('ignore'); hi=np.nanmax(out['dH'],axis=1); lo=np.nanmin(out['dL'],axis=1)
        tr=np.nanmax(np.c_[hi-lo,abs(hi-pc),abs(lo-pc)],axis=1)/lc
    has=np.flatnonzero(np.isfinite(tr)); a=np.full(ND,np.nan); aa=pd.Series(tr[has]).rolling(20,min_periods=15).mean().values; a[has]=aa
    p=np.full(ND,np.nan); p[has[1:]]=aa[:-1]; out['PAp']=p        # 昨天收盤時的 ATR20（% of price）
    r_=np.full(ND,np.nan); r_[has]=lc[has]/pc[has]-1; out['RC']=r_   # 收盤對收盤（同合約）
    out['NC']=out['nC'][:,-1]; nv=np.nansum(np.nan_to_num(out['nV']),axis=1); out['NC']=np.where(nv>0,out['NC'],np.nan); out['HN']=nv>0
    for s in 'dn':
        B,J=bfill_open(out[s+'O'],np.nan_to_num(out[s+'V']),out[s+'C']); out[s+'B']=B; out[s+'J']=J
    np.savez(fn,**{a:(np.asarray(b,np.float32) if isinstance(b,np.ndarray) and b.dtype==np.float64 and b.ndim==2 else b) for a,b in out.items()}); return prod(k)
@njit(cache=True)
def walk2(O,H,L,C,V,row,ent,end,side,sl,tp):
    """像 px.walk，但進場價＝第 ent 分鐘以後第一筆成交的開盤價；出場也要有成交（停損：碰到就用停損價或那分鐘開盤價，較差者）。回傳 (每單位價格損益, 原因, 出場欄, 進場價, 進場欄)。"""
    n=len(row); R=np.full((n,5),np.nan)
    for k in range(n):
        r=row[k]; i=ent[k]; s=side[k]
        while i<=end[k] and not (V[r,i]>0): i+=1
        if i>end[k]: continue
        e=O[r,i]; st=e-s*sl[k]; tg=e+s*tp[k]; out=np.nan; why=0; j=i; last=C[r,i]
        while j<=end[k]:
            if V[r,j]>0:
                if j>i:
                    if s*(O[r,j]-st)<=0: out=O[r,j]; why=1; break
                    if tp[k]>0 and s*(O[r,j]-tg)>0: out=O[r,j]; why=2; break
                lo=L[r,j] if s>0 else H[r,j]; hi=H[r,j] if s>0 else L[r,j]
                if s*(lo-st)<=0: out=st; why=1; break
                if tp[k]>0 and s*(hi-tg)>=.00003*e: out=tg; why=2; break
                last=C[r,j]
            j+=1
        if why==0: j=end[k]; out=last
        R[k,0]=s*(out-e); R[k,1]=why; R[k,2]=j; R[k,3]=e; R[k,4]=i
    return R
UPTX=PC>MA60
def by(x,lab): return ' '.join(f'{a}:{np.nansum(x[lab==a]):+.1f}' for a in np.unique(lab))
def rng_flip_p(x,n=5000,seed=0):
    """每筆方向丟硬幣：平均 >= 觀察值 的機率（扣成本前的毛利用 x）。"""
    r=np.random.default_rng(seed); x=x[np.isfinite(x)]; z=(r.integers(0,2,(n,len(x)))*2-1)@x/len(x); return (z>=x.mean()).mean()
def best5(x): x=np.sort(x[np.isfinite(x)]); return x[:-5].mean() if len(x)>8 else np.nan
