"""修法 A 的性質測試：2018/7～2026/12 逐日重放。參考＝每天資料準時、跑一次。
比較：舊程式（step）和修過的（step_last）在『外資期貨或選擇權晚到、同一天跑 1～3 次』時，最後的部位、交易清單和參考一不一樣。"""
import sys,copy,importlib.util; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/ver/s1')
from acct import *
sp=importlib.util.spec_from_file_location('swfix','/home/user/taifex-15m/tools/swing.py'); FX=importlib.util.module_from_spec(sp); sp.loader.exec_module(FX)
R_,tx,st0=bt('new')
for b in tx: b['ma60']=b.get('ma')
s=bisect.bisect_left([b['d'] for b in tx],'2018-07-01'); B=tx
import numpy as np
def fresh(): return {'lastBar':B[s-1]['d'],'pos':None,'pending':None,'trades':[]}
def cl(st): return [(t['entryDate'],t['exitDate'],round(t['exit'],1)) for t in st['trades']]
def play(fn,late_f,late_o,runs,seed):
    rng=np.random.default_rng(seed); st=fresh(); allT={}; n=0; lateD=[]
    for i in range(s,len(B)):
        d=B[i]['d']; lf=rng.random()<late_f; lo=rng.random()<late_o; W=B[max(0,i-3):i+1]
        for r in range(runs if (lf or lo) else 1+int(rng.random()<.5)):
            zf={x:v for x,v in ZT.items() if x<d or (x==d and not(lf and r==0))}if False else None
            zf=dict(PZ[i][0]); zo=dict(PZ[i][1])
            if lf and r==0: zf.pop(d,None)
            if lo and r==0: zo.pop(d,None)
            st['bars']=None; st.pop('bars'); fn(st,W,zf,zo,None)
        if lf or lo: lateD.append(d)
        for t in cl(st): allT[t[0]]=t
    return allT,st
PZ={}
for i in range(s,len(B)):
    ds=[B[j]['d'] for j in range(max(0,i-3),i+1)]; PZ[i]=({d:ZT[d] for d in ds if d in ZT},{d:ZO[d] for d in ds if d in ZO})
ref,_=play(swing.step,0,0,1,0); rr=[t['entryDate'] for t in R_['txL'][1]]; print('參考的進場日和 run_rules（68 筆）比：只在參考',sorted(set(ref)-set(rr)),'只在 run_rules',sorted(set(rr)-set(ref))); r2,_=play(FX.step_last,0,0,1,0); print('準時：舊程式',len(ref),'筆，修過的',len(r2),'筆，相同',ref==r2)
for lf,lo in((0,.2),(.1,.1),(.3,.3),(1.,1.)):
    a=[play(swing.step,lf,lo,2,k)[0] for k in range(3)]; b=[play(FX.step_last,lf,lo,3,k)[0] for k in range(3)]
    miss=[len(set(ref)-set(x)) for x in a]; diff=[sum(1 for k in x if k in ref and x[k]!=ref[k]) for x in a]; extra=[len(set(x)-set(ref)) for x in a]
    print(f'期貨晚到 {lf:.0%}、選擇權晚到 {lo:.0%}：舊程式 漏掉 {miss} 筆、出場日不同 {diff} 筆、多出 {extra} 筆（參考 {len(ref)} 筆）｜修過的 和參考完全相同 {[x==ref for x in b]}',flush=True)
