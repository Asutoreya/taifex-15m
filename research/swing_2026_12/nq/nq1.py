"""事件研究：各訊號之後那斯達克的報酬（進場＝訊號後第一根開盤）。"""
from base import *
print('=====')
H=(5,10,20,40)
def fwd(i,h):
    if i>=len(NQ) or i+h-1>=len(NQ): return None
    return NQ[i+h-1]['c']/NQ[i]['o']-1
def study(name,idx,start='1990-01-01',end='2026-12-31'):
    idx=sorted(set(i for i in idx if i<len(NQ) and start<=NQ[i]['d']<=end))
    base=[i for i in range(len(NQ)) if start<=NQ[i]['d']<=end]
    row=[f'{name}（{len(idx)} 次）']
    for h in H:
        a=np.array([fwd(i,h) for i in idx if fwd(i,h) is not None]); b=np.array([fwd(i,h) for i in base if fwd(i,h) is not None])
        if len(a)<3: row.append('-'); continue
        # 重疊樣本：用 h 天不重疊的近似 t
        neff=max(2,len(a)*min(1,5/h)); t=(a.mean()-b.mean())/(a.std()/np.sqrt(neff))
        row.append(f'{h}天 {a.mean()*100:+.2f}%（基準 {b.mean()*100:+.2f}%，勝率 {np.mean(a>0)*100:.0f}%，t≈{t:.1f}）')
    print('  '.join(row))
def ix_after(dates): return [nq_index(d) for d in dates]
def ix_next(conds): return [i+1 for i in range(len(NQ)-1) if conds(i)]
P1=('2018-08-09','2026-12-31')
for lab,(s,e) in (('2018/8～2026/12',P1),('2018/8～2022/6',('2018-08-09','2022-06-30')),('2022/7～2026/12',('2022-07-01','2026-12-31'))):
    print('\n'+lab)
    study('外資期貨 z ≥ +1.5',ix_after([d for d,z in ZT.items() if z>=1.5]),s,e)
    study('外資期貨 z ≤ −1.5',ix_after([d for d,z in ZT.items() if z<=-1.5]),s,e)
    study('美國散戶 z ≤ −1.5',ix_after([SG.release(d) for d,z in ZU.items() if z<=-1.5]),s,e)
    study('美國散戶 z ≥ +1.5',ix_after([SG.release(d) for d,z in ZU.items() if z>=1.5]),s,e)
print('\n2011/7～2026/12（散戶資料全期）')
study('美國散戶 z ≤ −1.5',ix_after([SG.release(d) for d,z in ZU.items() if z<=-1.5]),'2011-07-01')
study('美國散戶 z ≥ +1.5',ix_after([SG.release(d) for d,z in ZU.items() if z>=1.5]),'2011-07-01')
for lab,s,e in (('1990～2026','1990-01-01','2026-12-31'),('1990～2009','1990-01-01','2009-12-31'),('2010～2026','2010-01-01','2026-12-31'),('2018/8～2026/12','2018-08-09','2026-12-31')):
    print('\n'+lab+'（那斯達克自己的訊號）')
    up=lambda i,n: NQ[i][f'ma{n}'] and NQ[i]['c']>NQ[i][f'ma{n}']
    study('收盤站上 200 日線（當天穿越）',ix_next(lambda i: i and up(i,200) and not up(i-1,200)),s,e)
    study('在 200 日線上（每天）',ix_next(lambda i: up(i,200)),s,e)
    study('在 200 日線下（每天）',ix_next(lambda i: NQ[i]['ma200'] and not up(i,200)),s,e)
    study('VIX ≥ 25 且站上 20 日線（穿越）',ix_next(lambda i: i and VIX.get(NQ[i]['d'],0)>=25 and up(i,20) and not up(i-1,20)),s,e)
    study('VIX ≥ 30（每天）',ix_next(lambda i: VIX.get(NQ[i]['d'],0)>=30),s,e)
