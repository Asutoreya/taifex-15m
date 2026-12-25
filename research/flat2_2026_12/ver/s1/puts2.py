"""跌停／大跳空那一天，價外週賣權能擋多少（1.5 倍、抱多單的日子；賣權口數＝對齊部位名目；IV 跳空後 ×1.5）。沒有真實賣權報價，只是量級。"""
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/ver/s1')
import io,contextlib
with contextlib.redirect_stdout(io.StringIO()): from puts import *
for g in(-.05,-.07,-.10):
    L=[(l,IV[d]/100 if IV[d]>2 else IV[d]) for d,l in zip(ds,lev) if l>.05 and d in IV]; b=np.array([l*g for l,_ in L]); s=f'跳空 {g:.0%}：沒買 中位 {np.median(b)*100:.0f}% 最差 {b.min()*100:.0f}%'
    for otm,sk in((.05,1.25),(.07,1.4),(.10,1.6)):
        x=np.array([l*(g+bs(1+g,1-otm,5/365,min(v*sk*1.5,2.))-bs(1.,1-otm,6/365,v*sk)) for l,v in L]); s+=f'｜價外 {otm:.0%} {np.median(x)*100:.0f}%／{x.min()*100:.0f}%'
    print(s)
v=IV['2026-12-24']/100
for otm,sk in((.05,1.25),(.07,1.4),(.10,1.6)): p=bs(38306,38306*(1-otm),6/365,v*sk); print(f'現在（7 天 IV {v:.0%}）價外 {otm:.0%} 履約價約 {38306*(1-otm):,.0f}：估 {p:,.0f} 點＝一口 {p*50:,.0f} 元／週（40 萬的 {p*50/4e5*100:.1f}%），一口蓋住 {38306*50/1e4:.0f} 萬名目（＝40 萬帳戶的 {38306*50/4e5:.1f} 倍）')
