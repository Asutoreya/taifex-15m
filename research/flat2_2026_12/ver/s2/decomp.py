"""40 萬、指數 38,300：新規則比現行多的 2%／年是哪些單來的；−11% 回落是哪一段；0.75 和 0.5 ATR 停損在全部日子差多少。"""
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/ver/s2')
from vol import *
CAP=4e5; PX=38300.; a=pnl(CAP,.02); b=pnl(CAP,X2(V)); qa,ka=lots(CAP,.02,V); qb,kb=lots(CAP,X2(V),V); d=b[0]-a[0]
print('口數與停損的變化（筆數、每年貢獻 %、平均 r／rS）')
import collections; K=collections.defaultdict(list)
for i in range(len(V)): K[(f'{qa[i]:.0f}口{ka[i]}',f'{qb[i]:.0f}口{kb[i]}')].append(i)
for k,v in sorted(K.items(),key=lambda x:-abs(d[x[1]].sum())): v=np.array(v); print(f'  {k[0]:8s}→ {k[1]:8s} {len(v):3d} 筆 波動 {V[v].min()*100:.2f}～{V[v].max()*100:.2f}% 每年 {d[v].sum()/YRS*100:+.2f}%｜平均 r {R[v].mean():+.3f} rS {RS[v].mean():+.3f}｜gap10 {KG[v].sum()} night {(~KG[v]).sum()}')
def ddseg(p):
    x=np.zeros(len(DAYS)); np.add.at(x,IDX,p); c=np.cumsum(x); pk=np.maximum.accumulate(np.r_[0,c])[1:]; j=(c-pk).argmin(); i=np.flatnonzero(c[:j+1]>=pk[j]-1e-12); return (DAYS[i[-1]] if len(i) else DAYS[0]),DAYS[j],(c-pk).min()*100
s,e,x=ddseg(a[0]); print(f'\n現行最大回落 {x:.1f}%：{s} → {e}；同一段新規則'); 
for i in range(len(V)):
    q=DAYS[IDX[i]]
    if s<q<=e and (abs(a[0][i])>.004 or abs(b[0][i])>.004): print(f'   {ALL[i]["d"]} {"gap" if KG[i] else "night"} 波動 {V[i]*100:.2f}% r {R[i]:+.2f} rS {RS[i]:+.2f}｜現行 {qa[i]:.0f} 口 {ka[i]} → {a[0][i]*100:+.2f}%｜新 {qb[i]:.0f} 口 {kb[i]} → {b[0][i]*100:+.2f}%')
print('新規則最大回落',ddseg(b[0]))
print('\n0.75 減 0.5 ATR（全部日子）'); 
for nm,L in(('gap10 全部',[t for t in B if t['kind']=='g']),('gap10 全部 波動≥2.785%',[t for t in B if t['kind']=='g' and t['v']>=.02785]),('gap10 允許',G),('night 全部',[t for t in B if t['kind']=='n']),('night 全部 波動≥2.785%',[t for t in B if t['kind']=='n' and t['v']>=.02785]),('night 允許',N),('兩招 允許 波動≥2.785%',[t for t in ALL if t['v']>=.02785])):
    x=np.array([t['r']-t['rS'] for t in L]); print(f'  {nm:22s} {len(x):4d} 筆 差 {x.mean():+.3f}（t {x.mean()/x.std(ddof=1)*len(x)**.5:.1f}）結果不同 {int((abs(x)>1e-9).sum())} 筆，0.75 {np.mean([t["r"] for t in L]):+.3f} 0.5 {np.mean([t["rS"] for t in L]):+.3f}')
