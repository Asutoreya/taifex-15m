import sys; sys.path.insert(0,'/home/claude/work/repo/research/swing_2026_12/health')
from common import *
import json, collections
E1='2026-12-24'
import common as CM, live_backtest as LB
def seg_state(seg):
    global S1
    if seg=='new':
        R_,tx,_=rules(start=S0,end=E1); st0=S0
    else:
        R_,tx,_=rules(start=O0,end=O1,ZT=ZTL,ZO={},D1=DAYL); st0=O0
    op=lambda t:[dict(t,exitDate='9999')] if t else []
    L_=R_['txL'][1]+op(R_['txL'][0]); P_=[dict(r,exitDate=r['exitDate'] or '9999') for r in R_['runs']]; H_=R_['txS'][1]+op(R_['txS'][0])
    S.LIVE_START=st0; sysm=R_['longs']+[(R_['txS'][0],R_['txS'][1])]; path=dict(S.sleeve_path(ES,sysm,tx)); out={}
    for b in tx:
        d=b['d']
        if d<st0: continue
        on=lambda T:any(t['entryDate']<=d<t['exitDate'] for t in T)
        out[d]=('long' if on(L_) else 'post' if on(P_) else 'short' if on(H_) else '0050' if path.get(d,0)>0 else 'flat',path.get(d,0.),bool(S.busy_open(d,sysm)))
    return out,R_,tx,st0
if __name__=='__main__':
    for seg in('old','new'):
        st_,R_,tx,st0=seg_state(seg); c=collections.Counter(v[0] for v in st_.values()); n=len(st_)
        print(seg,min(st_),max(st_),n,{k:f'{v} ({v/n*100:.0f}%)' for k,v in c.items()})
        ds=sorted(st_)
        for lab,cond in(('完全空手(現金)',lambda x:x=='flat'),('沒有台指部位(含0050)',lambda x:x in('flat','0050'))):
            runs=[];k=0
            for d in ds+[None]:
                if d and cond(st_[d][0]): k+=1
                elif k: runs.append((prev,k));k=0
                prev=d
            L=np.array([r[1] for r in runs]); print('  ',lab,'段數',len(L),'中位',np.median(L),'平均 %.1f'%L.mean(),'最長',L.max(),'75分位',np.percentile(L,75), '天數加權: 長度>=10天的佔 %.0f%%'%(L[L>=10].sum()/L.sum()*100))
        y={}
        for d in ds: y.setdefault(d[:4],collections.Counter())[st_[d][0]]+=1
        for k in y: print('  ',k,dict(y[k]))
        json.dump({d:list(v) for d,v in st_.items()},open(f'/home/claude/work/state_{seg}.json','w'))
