"""規格 2：①對帳 ②變弱是不是真的：任意斷點的最大 t（打散順序的 p）、線性趨勢、不設門檻的迴歸斜率逐年、鄰近 60 組在 2023 以後 ③外國指數 ④觀察 20 筆分得出來嗎。"""
import sys,pickle; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/ver/s3')
from q2a import *
M={d:(L,r,f) for d,L,r,f in pickle.load(open(S+'ver/s3/mine_fade.pkl','rb'))}; P={p['交易日']:p for p in csv.DictReader(open(S+'prop/trades_fade.csv'))}; me={d for d,v in M.items() if v[2]>0}
ix={d:i for i,d in enumerate(dates)}
print('① 他有我沒有',[(d,P[d]['L'],P[d]['淨損益ATR'],'前一晚',dates[prevT[ix[d]]],'美股開' if dates[prevT[ix[d]]] in spx else '美股沒開') for d in P if d not in me],'我有他沒有',[d for d in me if d not in P]); c=[d for d in P if d in me]; print('   共同',len(c),'損益差最大',max(abs(M[d][1]-float(P[d]['淨損益ATR'])) for d in c).__round__(4))
t=np.load(S+'ver/s3/fade_tab.npy'); r,q=fade(t); n=len(r); x=np.arange(n); y=q[:,6]; fl=q[:,4]>0
def sup(r):
    n=len(r); c=np.cumsum(r); T_=c[-1]; k=np.arange(int(.15*n),int(.85*n)); a=c[k-1]/k; b=(T_-c[k-1])/(n-k); s=r.std(ddof=1); return (a-b)/(s*np.sqrt(1/k+1/(n-k))),k
z,k=sup(r); i=np.argmax(z); rng=np.random.default_rng(4); pm=np.array([sup(rng.permutation(r))[0] for _ in range(4000)]); print('② 斷點最大 t',round(z[i],2),'在',dates[int(q[k[i],0])],'；打散順序後「變弱」單邊 p',round(np.mean(pm.max(1)>=z[i]),3),'雙邊 p',round(np.mean(abs(pm).max(1)>=abs(z).max()),3))
tr=lambda r:np.corrcoef(x,r)[0,1]; pt=np.array([tr(rng.permutation(r)) for _ in range(4000)]); print('   線性趨勢 相關',round(tr(r),3),'單邊 p',round(np.mean(pt<=tr(r)),3),'雙邊 p',round(np.mean(abs(pt)>=abs(tr(r))),3))
# 不設門檻：10:00−08:45（ATR）對 L 的斜率
L,mv=t[:,1],t[:,9]; Y=t[:,6]; 
def slope(m):
    a,b=np.clip(L[m],-2,2),np.clip(mv[m],-2,2); a=a-a.mean(); s=(a@b)/(a@a); e=b-b.mean()-s*a; se=(((a*e)**2).sum())**.5/(a@a); return s,se
print('   斜率（負＝修正）',{int(v):tuple(np.round(slope(Y==v),3)) for v in np.unique(Y)})
a,b=slope(Y<=2022),slope(Y>=2023); print('   2022 以前',np.round(a,3),'2023 以後',np.round(b,3),'差 t',round((b[0]-a[0])/(a[1]**2+b[1]**2)**.5,2),'；空手日 2023 以後',np.round(slope((Y>=2023)&(t[:,4]>0)),3),'空手日 2022 以前',np.round(slope((Y<=2022)&(t[:,4]>0)),3))
g=[]
for st0 in(60,90,120):
    for out in(585,600,615,630):
        tt=table(start=st0,out=out)
        for th in(.3,.35,.4,.45,.5): rr,qq=fade(tt,th); f=qq[:,4]>0; v=qq[:,6]>=2023; g.append((rr[f].mean(),rr[~v].mean(),rr[v].mean(),rr[v&f].mean(),rr[v&~f].mean()))
g=np.array(g); print('   鄰近 60 組 中位：空手',round(np.median(g[:,0]),3),f'（正的 {np.mean(g[:,0]>0)*100:.0f}%、最差 {g[:,0].min():+.3f}）','全部 2022 以前',round(np.median(g[:,1]),3),'全部 2023 以後',round(np.median(g[:,2]),3),f'（正的 {np.mean(g[:,2]>0)*100:.0f}%）','空手 2023 以後',round(np.median(g[:,3]),3),'不是空手 2023 以後',round(np.median(g[:,4]),3))
v=y>=2023; a,b=r[v&fl],r[v&~fl]; print('   2023 以後 空手',len(a),round(a.mean(),3),'不空手',len(b),round(b.mean(),3),'差 t',round((a.mean()-b.mean())/(a.var(ddof=1)/len(a)+b.var(ddof=1)/len(b))**.5,2))
sd=r[fl].std(ddof=1); from scipy.stats import norm; print('④ 每筆標準差',round(sd,2),'20 筆的標準誤',round(sd/20**.5,3),'；真實 +0.09 時 20 筆平均<0 被拿掉的機率',round(norm.cdf(-.09/(sd/20**.5)),2),'；真實 −0.02（只剩成本）時 20 筆平均≥+0.05 被放行的機率',round(1-norm.cdf((.05+.02)/(sd/20**.5)),2),'真實 −0.02 時被拿掉的機率',round(norm.cdf(.02/(sd/20**.5)),2))
