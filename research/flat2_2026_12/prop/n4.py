"""N4 夜盤改良的隨機檢定、逐年、往前走、成本、延後。"""
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/prop')
from n3 import *
SL1=.75; B={mm:both(mm,SL1) for mm in MM}; TG=(0.,.1,.2,.3); T0=(0.,.05,.1,.15,.2); GR=[(tg,t0,mm) for tg in TG for t0 in T0 for mm in (15,20,30,45,60,75)]
SG=np.array([sig(*g,1) for g in GR]); LA=np.array([B[g[2]][0] for g in GR]); SA=np.array([B[g[2]][1] for g in GR])
def tmat(S_,mask,LA=LA,SA=SA):
    x=np.where(S_>0,LA,np.where(S_<0,SA,np.nan))[:,mask]; n=np.isfinite(x).sum(1); m=np.nansum(x,1)/np.maximum(n,1); v=np.sqrt(np.nansum((x-m[:,None])**2,1)/np.maximum(n-1,1)); t=np.where(n>=15,m/v*np.sqrt(n),0); return t,m,n
RG=np.random.default_rng(7)
for lab,mk in (('沒台指',PN),('沒台指隔天有開',PN1),('抱0050',P5),('抱0050隔天有開',P51),('空手隔天有開',PF1),('全部',OK)):
    t,m,n=tmat(SG,mk); i=t.argmax(); obs=t.max(),np.median(t),np.median(m)
    # ① 丟硬幣：每個晚上方向隨機翻（整個搜尋重做）
    z=[]; 
    for _ in range(1500):
        e=RG.integers(0,2,ND)*2-1; tt,mm_,_n=tmat(SG*e,mk); z.append((tt.max(),np.median(tt),np.median(mm_)))
    z=np.array(z)
    # ② 平移：訊號往後錯開 k 個有效晚上（保留訊號自己的先後關係）
    ix=np.flatnonzero(OK&mk); y=[]
    for k in range(5,len(ix)-5,max(1,len(ix)//600)):
        S2=np.zeros_like(SG); S2[:,ix]=np.roll(SG[:,ix],k,axis=1); tt,mm_,_n=tmat(S2,mk); y.append((tt.max(),np.median(tt),np.median(mm_)))
    y=np.array(y); p=lambda q:tuple(round(float((q[:,j]>=obs[j]).mean()),4) for j in range(3))
    print(f'{lab} {len(GR)}組：最好 t {obs[0]:.2f} {GR[i]} n={n[i]} 平均{m[i]:+.3f}；中位 t {obs[1]:.2f}、中位平均 {obs[2]:+.3f}｜丟硬幣校正 p（最好 t、中位 t、中位平均）{p(z)}｜平移 p {p(y)}')
# 加入「同向」這個條件本身是不是挑出來的：同向−反向 的差，隨機把每晚的『同向／反向』標籤對調
print('\n同向 − 反向 的差（t0=.15、30 分）')
q=sig(0.,.15,30,1); r_=sig(0.,.15,30,-1); 
for lab,mk in (('全部',OK),('沒台指',PN),('抱0050',P5),('空手',PF1),('有台指',PP)):
    x=pnl(q,B[30])[mk]; y=pnl(r_,B[30])[mk]; x=x[np.isfinite(x)]; y=y[np.isfinite(y)]; al=np.r_[x,y]; d=x.mean()-y.mean(); k=len(x); c=0
    for _ in range(4000): z=RG.permutation(al); c+=(z[:k].mean()-z[k:].mean()>=d)
    print(lab,f'同 {len(x)} {x.mean():+.3f}（t{tstat(x):.1f}）反 {len(y)} {y.mean():+.3f}（t{tstat(y):.1f}）差 {d:+.3f} 單尾 p {c/4000:.4f}')
