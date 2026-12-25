"""『波動大多押』的證據強度：台指早盤單（2011 起全部日子）與夜盤單（2017/5 起全部晚上）。
(1) 門檻從 1.0 到 2.5 高低兩邊的差；(2) 把 ATR% 的標籤整段平移（保留波動的群聚）1,000 次，看真的差是不是碰巧；(3) 前半／後半；(4) 用『到當天為止的中位數』當門檻；(5) 9×鄰近參數的進場取中位。"""
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/w')
from sz0 import *
AP=PA/PC; ALL=np.isfinite(AP); rng=np.random.default_rng(5)
from base_short import gap10 as G,night as N
med=pd.Series(AP).expanding(250).median().shift(1).values
def split(r,x,hi): a,b=x[hi[r]],x[~hi[r]]; return a.mean()-b.mean(),a,b
def perm(r,x,ap,th,n=1000):
    base=split(r,x,ap>=th)[0]; k=np.array([split(r,x,np.roll(ap,rng.integers(120,len(ap)-120))>=th)[0] for _ in range(n)]); return (np.nan_to_num(k,nan=-9)>=base).mean()
sets={}
for lab,fn,grid in (('早盤單',lambda **k:G(mask=ALL,**k),[dict(th=t,k=m) for t in (.15,.2,.25) for m in (59,74,89)]),('夜盤單',lambda **k:N(mask=None,**k),[dict(th=t,mm=m) for t in (.1,.15,.2) for m in (20,30,40)])):
    r,s,x,*_=fn(); y=YR[r]; ok=np.isfinite(AP[r]); r,x,y=r[ok],x[ok],y[ok]; d,a,b=split(r,x,AP>=.015); print('%s 門檻1.5%%：高 %d 筆 %+.3f t%.1f｜低 %d 筆 %+.3f t%.1f｜差 %+.3f，平移標籤 p=%.3f'%(lab,len(a),a.mean(),tstat(a),len(b),b.mean(),tstat(b),d,perm(r,x,AP,.015)))
    print('   門檻掃描 差',{t:round(split(r,x,AP>=t/100)[0],3) for t in (1.,1.1,1.2,1.3,1.4,1.5,1.6,1.7,1.8,2.,2.2,2.5)}); hm=AP>=med; k=np.isfinite(med[r]); d,a,b=split(r[k],x[k],hm); print('   用到當天為止的中位數：高 %d %+.3f t%.1f｜低 %d %+.3f t%.1f'%(len(a),a.mean(),tstat(a),len(b),b.mean(),tstat(b)))
    for p,q in ((2011,2014),(2015,2018),(2019,2022),(2023,2026)):
        m=(y>=p)&(y<=q); 
        if m.sum()<20: continue
        d,a,b=split(r[m],x[m],AP>=.015); print('   %d-%d 高 %3d %+.3f｜低 %3d %+.3f'%(p,q,len(a),a.mean() if len(a) else np.nan,len(b),b.mean()))
    ds=[]
    for g in grid: q=fn(**g); ds.append(split(q[0],q[2],AP>=.015)[0])
    print('   9 組鄰近參數的差 中位 %+.3f 範圍 %+.3f～%+.3f'%(np.median(ds),min(ds),max(ds)))
