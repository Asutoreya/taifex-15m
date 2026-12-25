"""問題 2：和『平均停損風險相同的固定 X』比；把改善拆成 (a) 平均風險變大 (b) 整數口／0.5 ATR 停損變少 (c) 真的是高波動比較好。"""
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/ver/s2')
from vol import *
def line(nm,x): s=stat(x[0]); m=x[2]>0; print(f'  {nm:34s} 一年 {s[0]:+5.1f}% 回落 {s[1]:6.1f}% 夏普 {s[2]:.2f}｜平均停損風險 {x[1].mean()*100:.2f}%（每年合計 {x[1].sum()/YRS*100:.0f}%），用 0.5 ATR 的筆數 {int((np.abs(x[1]/np.maximum(x[2],1)/(10*V*38300./CAP)-.5)<1e-6).sum())}')
for CAP in(4e5,6e5,1e6,1e8):
    new=pnl(CAP,X2(V)); print(f'\n== {CAP/1e4:.0f} 萬'); line('現行 2%',pnl(CAP,.02)); line('新規則 3%／1.5%',new)
    g=np.arange(.01,.0401,.0002); rk=np.array([pnl(CAP,x)[1].mean() for x in g]); sel=np.flatnonzero(np.abs(rk-new[1].mean())<=.03*new[1].mean())       # 平均風險差 3% 以內的固定 X
    st_=np.array([stat(pnl(CAP,g[i])[0]) for i in sel]); print(f'  平均風險相同的固定 X（{g[sel[0]]*100:.2f}～{g[sel[-1]]*100:.2f}%，{len(sel)} 個）：一年 {st_[:,0].min():+.1f}～{st_[:,0].max():+.1f}%（平均 {st_[:,0].mean():+.1f}）回落 {st_[:,1].min():.1f}～{st_[:,1].max():.1f} 夏普 {st_[:,2].min():.2f}～{st_[:,2].max():.2f}（平均 {st_[:,2].mean():.2f}）')
    line('反過來 1.5%／3%（低波動放大）',pnl(CAP,X2(V,hi=.015,lo=.03))); line('只加大：3%／2%',pnl(CAP,X2(V,lo=.02))); line('只縮小：2%／1.5%',pnl(CAP,X2(V,hi=.02))); line('固定 2.5%',pnl(CAP,.025)); line('固定 3%',pnl(CAP,.03))
