"""FIN2 夜盤單的整體校正：3 種濾網（同向／不看方向／反向）× 門檻 × 分鐘 × 停損 × 4 種日子，整個搜尋重做（訊號往後平移 k 個有效晚上）。"""
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/prop')
from fin import *
MMs=(15,20,30,45,60,75); SLs=(.5,.75,1.); BB={(mm,sl):N.both(mm,sl) for mm in MMs for sl in SLs}
GR=[(sm,tg,t0,mm,sl) for sm in (1,0,-1) for tg in ((0.,.1,.2,.3) if sm else (0.,)) for t0 in (.05,.1,.15,.2) for mm in MMs for sl in SLs]; ix=np.flatnonzero(N.OK); n=len(ix)
SG=np.array([N.sig(tg,t0,mm,sm) for sm,tg,t0,mm,sl in GR])[:,ix].astype(np.float32); LA=np.nan_to_num(np.array([BB[(mm,sl)][0] for *_,mm,sl in GR])[:,ix]).astype(np.float32); SA=np.nan_to_num(np.array([BB[(mm,sl)][1] for *_,mm,sl in GR])[:,ix]).astype(np.float32); FM=np.array([x[0] for x in GR])
GP=(('空手',NF[ix]),('抱0050',E50[ix]),('沒台指',N.PN1[ix]),('全部',np.ones(n,bool)))
def st(S_):
    x=np.where(S_>0,LA,np.where(S_<0,SA,0)); on=(S_!=0); T=[]
    for _,m in GP: k=on[:,m].sum(1); s=x[:,m].sum(1); q=(x[:,m]**2).sum(1); me=s/np.maximum(k,1); v=np.sqrt(np.maximum(q/np.maximum(k,1)-me**2,1e-9)*k/np.maximum(k-1,1)); T.append(np.where(k>=15,me/v*np.sqrt(np.maximum(k,1)),np.nan))
    return np.array(T)          # 4×組數
O=st(SG); med=lambda T:np.array([[np.nanmedian(T[g][FM==sm]) for sm in (1,0,-1)] for g in range(4)]); mo=med(O); K=np.random.default_rng(4).permutation(np.arange(10,n-10))[:400]; mx=[];mm_=[];each=[]
for k in K: T=st(np.roll(SG,k,axis=1)); mx.append(np.nanmax(T)); e=med(T); mm_.append(np.nanmax(e)); each.append(e)
mx=np.array(mx); mm_=np.array(mm_); each=np.array(each); print(len(GR),'組 × 4 種日子；虛無：整張表最大 t 中位 %.2f、95%% %.2f；整塊中位 t 的最大值 95%% %.2f'%(np.median(mx),np.percentile(mx,95),np.percentile(mm_,95)))
for g,(nm,_) in enumerate(GP):
    for j,(sm,lab) in enumerate(((1,'同向'),(0,'不看方向'),(-1,'反向'))):
        q=O[g][FM==sm]; print(f'{nm} {lab}：最好 t {np.nanmax(q):.2f}（整體校正 p {(mx>=np.nanmax(q)).mean():.3f}）｜整塊中位 t {mo[g,j]:.2f}（單獨 p {(each[:,g,j]>=mo[g,j]).mean():.3f}、整體校正 p {(mm_>=mo[g,j]).mean():.3f}）')
