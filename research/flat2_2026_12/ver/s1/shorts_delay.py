"""gap10／night：推播後晚幾分鐘才下單（行情延遲、看手機），小帳戶 0.5 ATR 和 0.75 ATR 版；停損照『推播上的參考價』或『自己的成交價』。"""
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/ver/s1')
import shorts as Q, numpy as np, pickle
from shorts import *
G,T=pickle.load(open(S+'ver/tmp/shorts.pkl','rb')); g=[t for t in G if t['busy']==0 and t['d']>='2015-06-15']; n=[t for t in T if t['d']>='2015-06-15' and t['st1']=='flat' and t['b1']==0]
ix={d:i for i,d in enumerate(dates)}
def redo(t,kind,k,slm,ref):
    i=ix[t['d'] if kind=='g' else t['nd']]; a,b=DAY[i] if kind=='g' else NGT[i]; A=t['A']; d=t['s']
    base=600 if kind=='g' else (-150 if dst(t['d']) else -90)+30
    m=np.searchsorted(key[a:b],base+k,side='right')+a; end=(np.searchsorted(key[a:b],809 if i in sett else 824,side='right')+a) if kind=='g' else b
    if m>=end: return None
    e=O[m]; sl=slm*A; 
    if ref:      # 停損、停利用推播那一刻的參考價
        st0=t['e']-d*sl; tp0=t['e']+d*1.5*A
        if (e-st0)*d<=0: return None                    # 已經過停損價：不進
        sl2=(e-st0)*d; tp2=(tp0-e)*d if kind=='g' else None
    else: sl2=sl; tp2=1.5*A if kind=='g' else None
    x,w=run(m,end,e,d,sl2,tp2); x=(C[end-1] if kind=='g' else do[i]) if x is None else x
    return ((x/e-1)*d-COST)*e/A
def sm(x): x=np.array([v for v in x if v is not None]); return f'{len(x)} 筆 {(x>0).mean()*100:.0f}% {x.mean():+.3f}'
for kind,L in (('g',g),('n',n)):
    print('gap10' if kind=='g' else 'night')
    for k in (0,1,2,3,5,10,15,20): print(f'  晚 {k:2d} 分：0.5 版 自己成交價算停損 {sm([redo(t,kind,k,.5,0) for t in L])}｜用推播參考價的停損 {sm([redo(t,kind,k,.5,1) for t in L])}｜0.75 版 {sm([redo(t,kind,k,.75,0) for t in L])}')
r=np.array([t['rS'] for t in n]); r2=np.array([t['rS'] for t in g]); print('最差的單（ATR）：night 0.5 版',np.sort(r)[:5].round(2),'gap10 0.5 版',np.sort(r2)[:5].round(2),'→ 40 萬帳戶 1 口最差',round(r.min()*3.54,1),'%')
