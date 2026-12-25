"""(a) 期待值該打幾折：把每一組的平均換成比較實際的估計，再看新規則多賺多少。
(b) 只給 gap10 用、夜盤單照舊 2%。(c) 平滑版。(d) 線上的 ATR（沒還原換月）分組會不會不同。(e) 亂分組時的回落分布。"""
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/ver/s1'); sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/ver/s2')
from vol import *
H=V>=.015
def shift(tg,tn):
    """把四組平均換成 tg＝(gap10 高,低)、tn＝(night 高,低)，其他波動照舊。"""
    r,rs=R.copy(),RS.copy()
    for k,(a,b) in ((KG,tg),(~KG,tn)):
        for h,m in((H,a),(~H,b)): j=k&h; r[j]+=m-R[j].mean(); rs[j]+=m-R[j].mean()      # rS 平移同樣多，保留 0.5/0.75 的差
    return r,rs
def ln(nm,r,rs):
    s='';
    for cap in(4e5,1e6): a=stat(pnl(cap,.02,r=r,rs=rs)[0]); b=stat(pnl(cap,X2(V),r=r,rs=rs)[0]); s+=f'｜{cap/1e4:.0f} 萬 現行 {a[0]:+.1f}%（夏普 {a[2]:.2f}）→ 新 {b[0]:+.1f}%（{b[2]:.2f}），多 {b[0]-a[0]:+.1f}'
    print(f'  {nm:40s}{s}')
print('(a) 每年報酬'); f=lambda k,h:R[k&h].mean(); print('   回測的四組平均 gap10 高/低',f(KG,H).round(3),f(KG,~H).round(3),'night 高/低',f(~KG,H).round(3),f(~KG,~H).round(3))
ln('回測原樣',R,RS); ln('全部日子的平均（0.114/0.040、0.060/0.033）',*shift((.114,.040),(.060,.033))); ln('折衷（0.086/0.041、0.090/0.060）',*shift((.086,.041),(.090,.060)))
ln('高低沒差別（gap10 0.076、night 0.075）',*shift((.076,.076),(.075,.075))); ln('外國那麼小的差（gap10 0.09/0.06、night 0.075）',*shift((.09,.06),(.075,.075)))
print('(b)(c) 其他寫法（一年%/回落%/夏普）')
ALT={'現行 2%':np.full(len(V),.02),'規格：3%／1.5%':X2(V),'只給 gap10，夜盤單照舊 2%':np.where(KG,X2(V),.02),'只加大：3%／2%':X2(V,lo=.02),'只加大、只給 gap10':np.where(KG,X2(V,lo=.02),.02),'平滑：1%→1.5%、2%→3% 之間直線':np.clip(.015+(V-.01)*1.5,.015,.03),'固定 2.5%':np.full(len(V),.025)}
for nm,X in ALT.items(): print(f'  {nm:26s}'+'｜'.join(f'{c/1e4:.0f} 萬 '+'/'.join(f'{x:+.1f}' if i<2 else f'{x:.2f}' for i,x in enumerate(stat(pnl(c,X)[0]))) for c in(4e5,6e5,1e6,3e6)))
print('(e) 把『高／低』標籤亂分（人數一樣、口數照自己的 ATR），2,000 次')
rng=np.random.default_rng(8)
for cap in(4e5,6e5,1e6,1e8):
    t=stat(pnl(cap,X2(V))[0]); Z=np.array([stat(pnl(cap,np.where(rng.permutation(H),.03,.015))[0]) for _ in range(2000)]); print(f'  {cap/1e4:6.0f} 萬 真的 {t[0]:+.1f}/{t[1]:.1f}/{t[2]:.2f}｜亂分 中位 {np.median(Z[:,0]):+.1f}/{np.median(Z[:,1]):.1f}/{np.median(Z[:,2]):.2f}｜p 年報酬 {np.mean(Z[:,0]>=t[0]):.3f}、回落 {np.mean(Z[:,1]>=t[1]):.3f}、夏普 {np.mean(Z[:,2]>=t[2]):.3f}')
