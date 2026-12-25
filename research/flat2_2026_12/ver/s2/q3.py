"""問題 3：會不會變差。新規則 vs 現行（固定 2%）vs 平均風險相同的固定 X，一次換一個條件；最後把所有條件一起亂數抽。"""
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/ver/s2')
from vol import *
D0=np.array([np.datetime64(d) for d in DAYS]); 
def run(cap=4e5,px=38300.,th=.015,hi=.03,lo=.015,mask=None,intq=True):
    m=np.ones(len(V),bool) if mask is None else mask; f=lambda X:pnl(cap,X,px,intq,V[m],R[m],RS[m]); a,b=f(.02),f(X2(V[m],th,hi,lo)); i=IDX[m]; y=(max(i)-min(i))/245 if mask is not None else YRS
    # 平均風險相同的固定 X
    g=np.arange(.008,.045,.0004); rk=np.array([f(x)[1].mean() for x in g]); near=np.argsort(np.abs(rk-b[1].mean()))[:3]; e=np.mean([stat(f(g[k])[0],i,yrs=y) for k in near],0)
    return stat(a[0],i,yrs=y),stat(b[0],i,yrs=y),e,a[1].mean()*100,b[1].mean()*100
def pr(nm,x): a,b,e,ra,rb=x; print(f'  {nm:28s} 現行 {a[0]:+5.1f}/{a[1]:6.1f}/{a[2]:.2f} → 新 {b[0]:+5.1f}/{b[1]:6.1f}/{b[2]:.2f}｜同風險固定 X {e[0]:+5.1f}/{e[1]:6.1f}/{e[2]:.2f}｜平均停損風險 {ra:.2f}→{rb:.2f}%')
print('一年%/回落%/夏普，40 萬，指數 38,300'); pr('規格',run())
print('門檻'); [pr(f'≥{t*100:.2f}%',run(th=t)) for t in(.008,.01,.0125,.015,.0175,.02,.025,.03)]
print('X 高／低'); [pr(f'{h*100:.1f}%／{l*100:.1f}%',run(hi=h,lo=l)) for h,l in((.025,.015),(.03,.01),(.03,.02),(.035,.015),(.04,.015),(.04,.02),(.025,.02))]
Yy=np.array([t['y'] for t in ALL])
print('年代'); [pr(nm,run(mask=m)) for nm,m in(('2015/6～2018/7',np.array([t['d']<'2018-08' for t in ALL])),('2018/8～2020',np.array(['2018-08'<=t['d']<'2021' for t in ALL])),('2021～2023',np.array(['2021'<=t['d']<'2024' for t in ALL])),('2024～2026',np.array([t['d']>='2024' for t in ALL])),('拿掉 2026',Yy!=2026),('拿掉 2020',Yy!=2020),('拿掉 2021',Yy!=2021),('拿掉 2024',Yy!=2024))]
print('兩招分開'); pr('只有 gap10',run(mask=KG)); pr('只有 night',run(mask=~KG))
print('指數水準（本金 40 萬）'); [pr(f'{p:,.0f} 點',run(px=p)) for p in(15000.,20000.,25000.,30000.,35000.,45000.,50000.,60000.,75000.)]
print('本金（指數 38,300）'); [pr(f'{c/1e4:.0f} 萬',run(cap=c)) for c in(2.5e5,3e5,3.5e5,4e5,4.5e5,5e5,6e5,8e5,1e6,1.5e6,3e6)]
# 全部一起亂抽
rng=np.random.default_rng(4); W=[]
for _ in range(1500):
    W.append(run(cap=rng.uniform(3e5,1.5e6),px=rng.uniform(25000,55000),th=rng.uniform(.01,.022),hi=rng.uniform(.025,.035),lo=rng.uniform(.012,.018)))
a=np.array([w[0] for w in W]); b=np.array([w[1] for w in W]); e=np.array([w[2] for w in W]); ra=np.array([w[3] for w in W]); rb=np.array([w[4] for w in W])
print(f'\n亂抽 1,500 組（本金 30～150 萬、指數 2.5～5.5 萬、門檻 1.0～2.2%、X 高 2.5～3.5%、低 1.2～1.8%）\n  新 贏現行：年報酬 {np.mean(b[:,0]>a[:,0])*100:.0f}%、回落 {np.mean(b[:,1]>a[:,1])*100:.0f}%、夏普 {np.mean(b[:,2]>a[:,2])*100:.0f}%｜中位差 {np.median(b-a,0).round(2)}｜平均風險 {np.median(ra):.2f}→{np.median(rb):.2f}%\n  新 贏同風險固定 X：年報酬 {np.mean(b[:,0]>e[:,0])*100:.0f}%、回落 {np.mean(b[:,1]>e[:,1])*100:.0f}%、夏普 {np.mean(b[:,2]>e[:,2])*100:.0f}%｜中位差 {np.median(b-e,0).round(2)}')
