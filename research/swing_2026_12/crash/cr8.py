import sys; sys.path.insert(0,'/home/claude/work/st')
from cr1 import *
from live_backtest import *
import copy
print('=====')
M_=10*36915/10700
R_,tx,sx=rules(end='2026-12-17'); D_=[b['d'] for b in tx]
def pvd(d): k=bisect.bisect_left(D_,d)-1; return D_[max(k,0)]
def mod(R0,th,k=1.,full=False,cap=None):
    Q=copy.deepcopy(R0)
    for x in Q['txL'][1]+([Q['txL'][0]] if Q['txL'][0] else []):
        if vix_at(pvd(x['entryDate']))<th: continue
        if full and x['size']<1:
            x['lev']=x['lev']/x['size']; x['size']=1.; x['top']=None; x['adds']=[a for a in x.get('adds',[]) if a['kind']!='topup']
        x['lev']*=k
        if cap: x['lev']=min(x['lev'],cap*x['size'])
    return Q
for x in R_['txL'][1]:
    if vix_at(pvd(x['entryDate']))>=25: print('  ',x['entryDate'],'槓桿',round(x['lev'],2),'倉位',x['size'])
def per(v,a,b):
    w=[x for x in v if a<=x[0]<=b]; base=[x for x in v if x[0]<a]; b0=base[-1][1] if base else 1.
    w=[(d,e/b0)+tuple(r[2:]) for (d,e,*r),(_,_,*__) in zip(w,w)]
    return st(w)
V={}
for lab,args in [('現在',None),('VIX≥25 不減半',(25,1.,True)),('VIX≥25 ×1.5',(25,1.5)),('VIX≥25 ×1.5（上限 2.5 倍）',(25,1.5,False,2.5)),('VIX≥25 不減半＋×1.5',(25,1.5,True)),('VIX≥25 ×2',(25,2.)),('VIX≥22.5 ×1.5',(22.5,1.5)),('VIX≥27.5 ×1.5',(27.5,1.5))]:
    Q=R_ if args is None else mod(R_,*args)
    for cap in (4e5,8e4):
        v=account(Q,tx,mult=M_,cap=cap); s=st(v); a=per(v,'2018-01-01','2021-12-31'); b=per(v,'2022-01-01','2026-12-31')
        dd=np.array([x[1] for x in v]); k=np.argmin(dd/np.maximum.accumulate(dd)); pk=int(np.argmax(dd[:k+1]))
        print(f"{lab:26s} {cap/1e4:.0f}萬 → {s['fin']*cap/4e5:7.0f}萬 年化 {s['cagr']:5.1f}% Sh {s['sh']:.2f} 回檔 {s['dd']:5.1f}%（{v[pk][0]}→{v[k][0]}）｜前段 {a['cagr']:5.1f}%/{a['dd']:5.1f}%｜後段 {b['cagr']:5.1f}%/{b['dd']:5.1f}%")
