"""放空 2 天之後再抱會怎樣：45 次逐筆、依天數的邊際報酬。"""
from live_backtest import *
R_,tx,sx=rules(end='2026-12-17'); ix={b['d']:i for i,b in enumerate(tx)}; n=len(tx)
O=np.array([b['o'] for b in tx]); C=np.array([b['c'] for b in tx]); H=np.array([b['h'] for b in tx]); Lw=np.array([b['l'] for b in tx]); D=[b['d'] for b in tx]
runs=[r for r in R_['runs'] if r['exitDate']]; ent=[ix[t['entryDate']] for t in R_['txL'][1]]+([ix[R_['txL'][0]['entryDate']]] if R_['txL'][0] else [])
print(len(runs))
rows=[]
for r in runs:
    x=r['x']; nx=min([e for e in ent if e>x] or [n-1])   # 下一筆多單進場
    if nx<=x+2: continue     # 多單先進場，沒得延長
    base=O[x+2]; lo=Lw[x+2:nx].min(); k=int(Lw[x+2:nx].argmin()); hi=H[x+2:x+2+k+1].max()
    rows.append((D[x],nx-x-2,(base-lo)/base*100,k,(hi-base)/base*100,(base-O[nx])/base*100))
print('可延長的次數',len(rows)); print('放空日 可延長天數 最多還能賺% 第幾天 途中最痛% 抱到下筆多單%')
for q in rows: print(q[0],q[1],*[round(v,1) for v in q[2:]])
print('--- 到第 k 天開盤（從第 2 天開盤回補價算起，沒有多單進場才算）')
for k in (1,2,3,5,8,10,15,20,30,40,60):
    v=[(O[r['x']+2]-O[r['x']+2+k])/O[r['x']+2]*100 for r in runs if min([e for e in ent if e>r['x']] or [n-1])>=r['x']+2+k and r['x']+2+k<n]
    v=np.array(v); print(k,len(v),'平均',v.mean().round(2),'中位',np.median(v).round(2),'勝率',(v>0).mean().round(2))
