import sys; sys.path.insert(0,'/home/claude/work/st')
from cr1 import *
from live_backtest import *
print('=====')
R_,tx,sx=rules(end='2026-12-17')
D_=[b['d'] for b in tx]; pv={D_[i]:D_[i-1] for i in range(1,len(D_))}
def pvd(d): 
    k=bisect.bisect_left(D_,d)-1; return D_[max(k,0)]
print(R_.keys())
for key in ('txL','soxL'):
    if key not in R_: continue
    t=R_[key][1]; v=np.array([vix_at(pvd(q['entryDate'])) for q in t]); r=np.array([q.get('wR',q.get('R',0)) for q in t]); y=np.array([q['entryDate'][:4] for q in t])
    print(key,len(t),'筆')
    for a,b in ((0,20),(20,25),(25,99)):
        m=(v>=a)&(v<b); print(f'   VIX {a}～{b}: {m.sum():2d} 筆 平均 {r[m].mean():+.2f}R 勝率 {np.mean(r[m]>0):.0%}')
    for p,(a,b) in (('2018-2021',('2018','2021')),('2022-2026',('2022','2026'))):
        mm=(y>=a)&(y<=b)
        for lo in (25,):
            h=mm&(v>=lo); l=mm&(v<lo)
            print(f'   {p}: VIX≥25 {h.sum()} 筆 {r[h].mean():+.2f}R 勝率 {np.mean(r[h]>0):.0%}｜其他 {l.sum()} 筆 {r[l].mean():+.2f}R 勝率 {np.mean(r[l]>0):.0%}')
# 獨立檢查：六個市場 1990 起，站上 20 日線的日子，VIX≥25 vs <25 之後 40 天
print('\n六個市場（1990 起）站上 20 日線那天進場，之後 40 個交易日：')
tot={'h':[],'l':[]}
for nm,m in MK.items():
    ds,C=series(m); j=bisect.bisect_left(ds,'1990-06-01'); ds,C=ds[j:],C[j:]
    cs=np.cumsum(np.r_[0,C]); ma=np.r_[np.full(19,np.nan),(cs[20:]-cs[:-20])/20]
    cross=[i for i in range(21,len(C)-40) if C[i]>ma[i] and C[i-1]<=ma[i-1]]
    h=[];l=[]
    for i in cross:
        v=vix_at(ds[i]); 
        if v is None or np.isnan(v): continue
        (h if v>=25 else l).append(C[i+40]/C[i]-1)
    h=np.array(h); l=np.array(l); tot['h']+=list(h); tot['l']+=list(l)
    print(f'  {nm:6s} VIX≥25 {len(h):3d} 次 中位 {np.median(h)*100:+5.1f}% 賺錢 {np.mean(h>0):.0%} 波動 {h.std()*100:4.1f}%｜其他 {len(l):3d} 次 {np.median(l)*100:+5.1f}% {np.mean(l>0):.0%} {l.std()*100:4.1f}%')
h=np.array(tot['h']); l=np.array(tot['l'])
print(f'  合計 VIX≥25 平均 {h.mean()*100:+.2f}%/波動 {h.std()*100:.1f}% → 每單位風險 {h.mean()/h.std():.2f}｜其他 {l.mean()*100:+.2f}%/{l.std()*100:.1f}% → {l.mean()/l.std():.2f}')
