"""相對版：波動 ≥ 自己過去 250 天中位數 → 3%，否則 1.5%。和規格、同風險固定 X 比；現在（ATR 1,416、38,306 點）各本金的實際差別；門檻附近一年會翻來翻去幾次。"""
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/ver/s2'); sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/ver/s1')
from vol import *
import shorts as Q
vd=Q.atr/Q.dc; ok=np.flatnonzero(np.isfinite(vd)); med={}
for j,i in enumerate(ok): med[Q.dates[i]]=np.median(vd[ok[max(0,j-250):j+1]]) if j>=60 else np.nan
M=np.array([med[t['vd']] for t in ALL]); RH=V>=M
def same(cap,X,mask=None):
    b=pnl(cap,X); g=np.arange(.008,.045,.0002); rk=np.array([pnl(cap,x)[1].mean() for x in g]); near=np.argsort(np.abs(rk-b[1].mean()))[:5]; return stat(b[0]),np.mean([stat(pnl(cap,g[k])[0]) for k in near],0),b[1].mean()*100
f=lambda s:f'{s[0]:+.1f}/{s[1]:.1f}/{s[2]:.2f}'
print('一年%/回落%/夏普｜同風險固定 X｜平均停損風險。相對高的筆數',int(RH.sum()),'絕對高',int((V>=.015).sum()),'兩種不同的筆數',int((RH!=(V>=.015)).sum()))
for nm,X in(('規格 絕對 1.5%',X2(V)),('相對中位數 3%/1.5%',np.where(RH,.03,.015)),('相對，只給 gap10（night 2%）',np.where(KG,np.where(RH,.03,.015),.02)),('絕對，只給 gap10',np.where(KG,X2(V),.02)),('兩個都高才 3%',np.where(RH&(V>=.015),.03,.015))):
    print(f'  {nm:26s}'+'｜'.join(f'{c/1e4:.0f} 萬 {f(a)} vs {f(e)}（{k:.2f}%）' for c,(a,e,k) in((c,same(c,X)) for c in(4e5,1e6,3e6))))
print('門檻翻動：2015 起每年平均', end=' '); d=np.array([vd[i] for i in ok if Q.dates[i]>='2015']); y=len(d)/245
print(f'絕對 1.5% {np.abs(np.diff((d>=.015).astype(int))).sum()/y:.1f} 次、相對 {np.abs(np.diff(np.array([vd[i]>=med[Q.dates[i]] for i in ok if Q.dates[i]>="2015"]).astype(int))).sum()/y:.1f} 次；波動 1.4～1.6% 的交易占 {np.mean((V>=.014)&(V<.016))*100:.0f}%')
print('最近的波動與中位數',[(Q.dates[i],round(vd[i]*100,2),round(med[Q.dates[i]]*100,2)) for i in ok[-1:]],'；2025、2026 年波動 ≥1.5% 的天數比例',{y:round(np.mean([vd[i]>=.015 for i in ok if Q.dates[i][:4]==y])*100) for y in('2023','2024','2025','2026')})
print('\n現在（ATR 1,416 點）各本金：現行 → 新規則')
A=1416.2
for cap in(3e5,4e5,5e5,6e5,8e5,1e6,1.5e6,2e6,3e6):
    o=[]
    for X in(.02,.03):
        q=np.floor(cap*X/(7.5*A)); k=.75
        if q<1: q=np.floor(cap*X/(5*A)); k=.5
        o.append((int(q),k,q*10*k*A,q*50*A))
    (q,k,s,w),(q2,k2,s2,w2)=o; print(f'  {cap/1e4:4.0f} 萬：{q} 口 {k} ATR，停損賠 {s:,.0f}（{s/cap*100:.1f}%），停用線 −5 ATR＝{-w/cap*100:.1f}% → {q2} 口 {k2} ATR，賠 {s2:,.0f}（{s2/cap*100:.1f}%），停用線 {-w2/cap*100:.1f}%')
