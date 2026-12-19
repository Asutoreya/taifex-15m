import sys; sys.path.insert(0,'/home/claude/work/st')
from cr1 import *
from live_backtest import *
import copy
print('=====')
M_=10*36915/10700
R_,tx,sx=rules(end='2026-12-17'); t=R_['txL'][1]; D_=[b['d'] for b in tx]; pv={D_[i]:D_[i-1] for i in range(1,len(D_))}
vx=lambda q:vix_at(pv[q['entryDate']])
def mod(R0,sel,how):
    Q=copy.deepcopy(R0)
    for x in Q['txL'][1]+([Q['txL'][0]] if Q['txL'][0] else []):
        if not sel(x): continue
        if how=='full' and x['size']<1:
            x['lev']=x['lev']/x['size']; x['size']=1.; x['top']=None; x['adds']=[a for a in x.get('adds',[]) if a['kind']!='topup']
        elif how=='x1.5': x['lev']*=1.5
    return Q
hv=[q for q in t if vx(q)>=25]; print('VIX≥25 的單',len(hv),'其中半倉',sum(q['size']<1 for q in hv),'；全部半倉',sum(q['size']<1 for q in t))
for q in hv: print('  ',q['entryDate'],'VIX',round(vx(q),1),'半倉' if q['size']<1 else '全倉',q['pct'],'% R',round(q['wR'],2))
line('現在',account(R_,tx,mult=M_))
for th in (20,22.5,25,27.5,30):
    for how in ('full','x1.5'):
        line(f'VIX≥{th} {"不減半" if how=="full" else "部位×1.5"}',account(mod(R_,lambda q:vx(q)>=th,how),tx,mult=M_))
# 對照：隨便挑同樣筆數
for how in ('full','x1.5'):
    real=st(account(mod(R_,lambda q:vx(q)>=25,how),tx,mult=M_)); n=len(hv); rng=np.random.default_rng(7); ids=[q['entryDate'] for q in t]; sim=[]
    pool=[q['entryDate'] for q in t if q['size']<1] if how=='full' else ids
    nn=min(n,len(pool)) if how=='full' else n
    if how=='full': nn=sum(q['size']<1 for q in hv)
    for _ in range(200):
        p=set(rng.choice(pool,nn,replace=False)); sim.append(st(account(mod(R_,lambda q:q['entryDate'] in p,how),tx,mult=M_)))
    print(how,'隨便挑',nn,'筆：年化中位',np.median([s['cagr'] for s in sim]).round(1),'比真的好',np.mean([s['cagr']>=real['cagr'] for s in sim]),'Sharpe 比真的好',np.mean([s['sh']>=real['sh'] for s in sim]),'回檔中位',np.median([s['dd'] for s in sim]).round(1))
