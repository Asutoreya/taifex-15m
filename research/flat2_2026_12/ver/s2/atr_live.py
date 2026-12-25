"""(d) 線上的 ATR20（tx_1d.csv 沒有還原換月）和我用的（1 分K 按比例還原）差多少、有幾筆分到不同組。"""
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/ver/s1')
from acct import *
sys.path.insert(0,S_+'ver/s2'); import vol as W
A={}
for nm in('old','new'):
    R_,tx,_=bt(nm)
    for b in tx: A[b['d']]=b['atr']/b['c'] if b.get('atr') else None
v2=np.array([A.get(t['vd']) or np.nan for t in W.ALL]); ok=np.isfinite(v2); x=v2[ok]/W.V[ok]-1
print('對得到',ok.sum(),'/',len(v2),'｜線上÷還原 中位',round(np.median(x)*100,2),'%，絕對差 95%',round(np.percentile(abs(x),95)*100,1),'%，最大',round(abs(x).max()*100,1),'%｜分到不同組',int(((v2>=.015)!=(W.V>=.015))[ok].sum()),'筆')
vv=np.where(ok,v2,W.V)
for cap in(4e5,1e6): print(f'  {cap/1e4:.0f} 萬 用線上 ATR：現行',np.round(W.stat(W.pnl(cap,.02,v=vv)[0]),2),'新',np.round(W.stat(W.pnl(cap,W.X2(vv),v=vv)[0]),2))
