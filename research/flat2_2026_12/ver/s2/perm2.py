"""把『挑門檻』也重做：每次平移／打散後，在 0.8～2.5% 的門檻裡取最大的 t，和真實資料的最大 t 比（校正後 p）。
平移有兩種：在『單』的順序上平移；在『交易日』上平移波動序列（單的日期不動）。也算成本造成的差。"""
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/ver/s2'); sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/ver/s1')
from vol import *
import shorts as Q
rng=np.random.default_rng(2); TH=np.arange(.008,.0251,.0005); vd=np.array([Q.atr[i]/Q.dc[i] for i in range(Q.N)]); ix={d:i for i,d in enumerate(Q.dates)}
def ts(v,r):
    out=[]
    for th in TH:
        h=v>=th; a,b=h.sum(),(~h).sum()
        out.append((r[h].mean()-r[~h].mean())/(r[h].var()/a+r[~h].var()/b)**.5 if a>=15 and b>=15 else -9)
    return np.array(out)
def rep(nm,L):
    L=[t for t in L if t['d']>='2011']; r=np.array([t['r'] for t in L]); v=np.array([t['v'] for t in L]); i=np.array([ix[t['vd']] for t in L]); n=len(L); k15=np.argmin(np.abs(TH-.015)); t0=ts(v,r)
    ok=np.flatnonzero(np.isfinite(vd)); lo,hi=ok[0],ok[-1]; M=hi-lo+1; vv=vd.copy(); m=np.isnan(vv); vv[m]=np.interp(np.flatnonzero(m),ok,vd[ok])
    day=np.array([ts(vv[lo+(i-lo+k)%M],r) for k in range(60,M-60,3)]); tr=np.array([ts(np.roll(v,k),r) for k in range(5,n-5)]); pm=np.array([ts(rng.permutation(v),r) for _ in range(1500)])
    f=lambda X:f'只看 1.5% p {np.mean(X[:,k15]>=t0[k15]):.3f}、挑門檻校正後 p {np.mean(X.max(1)>=t0.max()):.3f}'
    c=.00025*np.array([t['e'] for t in L])/np.array([t['A'] for t in L]); h=v>=.015
    print(f'{nm}：1.5% 的 t {t0[k15]:.2f}，最大 t {t0.max():.2f}（門檻 {TH[t0.argmax()]*100:.2f}%）｜打散 {f(pm)}｜單的順序平移 {f(tr)}｜交易日平移 {f(day)}｜成本造成的差 {c[~h].mean()-c[h].mean():+.3f} ATR',flush=True)
gA=[t for t in B if t['kind']=='g']; nA=[t for t in B if t['kind']=='n']
rep('gap10 全部日子',gA); rep('gap10 允許的日子',G); rep('night 全部晚上',nA); rep('night 允許的晚上',N)
# 換成連續的關係：r 對 log(波動)、對波動名次
from scipy.stats import spearmanr,theilslopes
for nm,L in(('gap10 全部',gA),('gap10 允許',G),('night 全部',nA),('night 允許',N)):
    v=np.array([t['v'] for t in L]); r=np.array([t['r'] for t in L]); x=np.log(v); b=np.polyfit(x,r,1)[0]; res=r-np.polyval(np.polyfit(x,r,1),x); se=res.std()/x.std()/len(x)**.5; s=spearmanr(v,r)
    print(f'{nm}：r 對 log(波動) 斜率 {b:+.3f}（t {b/se:.1f}；波動加倍 → {b*np.log(2):+.3f} ATR）、名次相關 {s[0]:+.3f}（p {s[1]:.2f}）')
