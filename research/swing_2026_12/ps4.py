"""(1) 只換出場：續抱但停損收很緊，想用小虧換大波段；(2) 全部交易日：各條件之後台指 5/10/20 天的報酬，分 1998～2018 和 2018 後。"""
import ps3
from ps3 import *
def tight(T,x,nx,k,be,only,maxd=60):
    """從 x+2 續抱。k＝最低＋k×ATR 移動停損；be＝停損不高於進場價；only＝賺錢才續抱"""
    i0=x+2; e=T['o'][i0]; c=T['c'][i0-1]; E0=T['o'][x]
    if only and c>=E0: return None
    ext=T['l'][x:i0].min(); st=ext+k*T['a'][i0-1]
    if be: st=min(st,E0)
    if T['o'][i0]>=st: return 0.0
    for i in range(i0,T['n']):
        if i>=nx or i-i0>=maxd: return (e-T['o'][i])/e*100
        if T['h'][i]>=st: return (e-max(st,T['o'][i]))/e*100
        ext=min(ext,T['l'][i]); st=min(st,ext+k*T['a'][i])
    return (e-T['c'][-1])/e*100
A=events(ZS,'2004-08-01','2018-08-01'); R_,tx,sx=rules(end='2026-12-17'); ent=sorted([ix[t['entryDate']] for t in R_['txL'][1]]+([ix[R_['txL'][0]['entryDate']]] if R_['txL'][0] else []))
B=[]
for r in R_['runs']:
    if r['exitDate']:
        x=ix[r['entryDate']]; nx=min([e for e in ent if e>x] or [T['n']])
        if nx>x+2: B.append((x,nx))
C_=events(ZT,'2018-08-09','2026-12-18'); D_=events(ZS,'2018-08-09','2026-12-18')
print('移動停損k 保本 只賺才抱 | 線上41次 | 2004-18 | 期貨z全部 | 2018後現貨z   （平均%／勝率）')
for k in (.75,1,1.5,2,3):
    for be in (0,1):
        for only in (0,1):
            o=[]
            for ev in (B,A,C_,D_):
                v=[q for q in (tight(T,x,nx,k,be,only) for x,nx in ev) if q is not None]; o.append(f'{np.mean(v):+.2f}/{np.mean(np.array(v)>0):.0%}({len(v)})')
            print(k,be,only,' | '.join(o))
print('\n全部交易日：條件成立後，台指之後 5/10/20 天平均漲跌%（減去同期平均）')
idx=[i for i in range(260,T['n']-21)]
def fw(i,k): return (T['o'][i+1+k]/T['o'][i+1]-1)*100
FW=np.array([[fw(i,k) for k in(5,10,20)] for i in idx]); per=np.array([T['d'][i]>='2018-08-09' for i in idx]); 
tab={}
for k,f in list(CND.items()):
    v=np.array([np.nan if False else bool(f(T['d'][i])) if VIX.i(T['d'][i])>70 else False for i in idx]); tab[k]=v
for k,f in TC.items():
    if '放空' in k: continue
    tab[k]=np.array([bool(f(T,i)) for i in idx])
import warnings; warnings.filterwarnings('ignore')
for k,v in tab.items():
    o=[]
    for p in (~per,per):
        m=v&p; base=FW[p].mean(0); o.append(f"{m.sum():5d}天 "+' '.join(f'{a:+.2f}({a-b:+.2f})' for a,b in zip(FW[m].mean(0),base)) if m.sum()>30 else '   —   '); 
    print(f'{k:22s} 前 {o[0]} | 後 {o[1]}')
np.save('/tmp/fw.npy',FW)
