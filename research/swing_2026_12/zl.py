"""進場 z 大小 vs 後來的 R；z 越大槓桿越大 vs 同平均槓桿的固定放大。"""
from live_backtest import *
import copy
from zvar import zc
M=10*36915/10700; END_='2026-12-17'
D=[b['d'] for b in TX]; pv={D[i]:D[i-1] for i in range(1,len(D))}
def rank(a): return np.argsort(np.argsort(a))
def zof(t,ZT=ZT,ZO=ZO):
    d=pv[t['entryDate']] if t['entryDate'] in pv else max(x for x in ZT if x<t['entryDate']); return ZT.get(d,np.nan),ZO.get(d,np.nan)
R_,tx,sx=rules(end=END_); t=R_['txL'][1]; Z=np.array([zof(x) for x in t]); r=np.array([x['R'] for x in t]); fut=Z[:,0]>=1.5
def rep(z,r,lab,cuts=(1.5,1.75,2,2.5,9)):
    rng=np.random.default_rng(0); c=np.corrcoef(rank(z),rank(r))[0,1]; p=np.mean([abs(np.corrcoef(rank(z),rank(rng.permutation(r)))[0,1])>=abs(c) for _ in range(5000)])
    print(f'\n{lab}：{len(z)} 筆，z 和 R 的等級相關 {c:+.2f}（p={p:.2f}）')
    for a,b in zip(cuts,cuts[1:]):
        m=(z>=a)&(z<b)
        if m.sum(): print(f'  z {a}～{b if b<9 else "以上"}: {m.sum():2d} 筆 平均 {r[m].mean():+.2f}R 中位 {np.median(r[m]):+.2f} 勝率 {(r[m]>0).mean():.0%}')
    hi=z>=2; d=r[hi].mean()-r[~hi].mean(); q=np.mean([ (lambda s:s[hi].mean()-s[~hi].mean())(rng.permutation(r))>=d for _ in range(5000)]); print(f'  ≥2：{hi.sum()} 筆 {r[hi].mean():+.2f}R；<2：{(~hi).sum()} 筆 {r[~hi].mean():+.2f}R；差 {d:+.2f}，靠運氣的機率 {q:.2f}')
    h=len(z)//2
    for nm,s in(('前半',slice(0,h)),('後半',slice(h,None))):
        zz,rr=z[s],r[s]; print(f'  {nm} ≥2 {rr[zz>=2].mean():+.2f}R({(zz>=2).sum()})  <2 {rr[zz<2].mean():+.2f}R({(zz<2).sum()})')
rep(Z[fut,0],r[fut],'台指・外資期貨 z 進場'); rep(Z[~fut,1],r[~fut],'台指・選擇權 z 進場')
zm=np.where(fut,Z[:,0],Z[:,1]); rep(zm,r,'台指・兩種合起來')
both=fut&(Z[:,1]>=1.5); print('\n期貨、選擇權同時 ≥1.5：',both.sum(),'筆',r[both].mean().round(2),'；只有一個',(~both).sum(),r[~both].mean().round(2))
s=R_['soxL'][1]; zs=np.array([zof(x)[0] for x in s]); rs=np.array([x['R'] for x in s]); m=np.array(['外資' in x['entryWhy'] for x in s])&(zs>=1.5); rep(zs[m],rs[m],'費半・外資期貨 z 進場')
# 帳戶：加大 vs 同平均的固定倍數
def scaled(R0,k):
    Q=copy.deepcopy(R0); ts=Q['txL'][1]
    for x in ts: x['lev']*=k(x)
    if Q['txL'][0]: Q['txL'][0]['lev']*=k(Q['txL'][0])
    return Q
def zx(x,ZT=ZT,ZO=ZO):
    a,b=zof(x,ZT,ZO); return a if a>=1.5 else b
def cmpk(lab,hi,lo=1.,R0=R_,zf=zx):
    f=lambda x:hi if zf(x)>=2 else lo
    w=[f(x) for x in R0['txL'][1]]; a=st(account(scaled(R0,f),tx,mult=M)); mean=np.mean(w); b=st(account(scaled(R0,lambda x:mean),tx,mult=M)); return a,b,mean
print('\n帳戶：40 萬，今天級距'); line('現在（不看 z）',account(R_,tx,mult=M))
for lab,hi,lo in(('z≥2 用 1.25 倍',1.25,1),('z≥2 用 1.5 倍',1.5,1),('z≥2 用 1.5、<2 用 0.75',1.5,.75),('反過來：z≥2 0.75、<2 1.25',.75,1.25),('z≥2 1、<2 0.5',1,.5)):
    a,b,mn=cmpk(lab,hi,lo); print(f"{lab:26s} {a['fin']:7.0f}萬 {a['cagr']:6.1f}% Sharpe {a['sh']:.2f} 回檔 {a['dd']:.1f}% ｜每筆都 ×{mn:.2f}：{b['fin']:7.0f}萬 {b['cagr']:6.1f}% {b['sh']:.2f} {b['dd']:.1f}%")
print('\n門檻改一下（高於門檻 ×1.5）');
for c in (1.6,1.75,2,2.25,2.5):
    f=lambda x:1.5 if zx(x)>=c else 1.; n=sum(zx(x)>=c for x in t); mn=np.mean([f(x) for x in t]); a=st(account(scaled(R_,f),tx,mult=M)); b=st(account(scaled(R_,lambda x:mn),tx,mult=M)); print(c,n,'筆',round(a['cagr'],1),round(a['sh'],2),round(a['dd'],1),'｜同平均',round(b['cagr'],1),round(b['sh'],2),round(b['dd'],1))
