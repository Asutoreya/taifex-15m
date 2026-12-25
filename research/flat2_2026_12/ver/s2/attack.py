"""推翻規格 V：拿掉最好 5／10 筆、延遲進場（高低波動分開）、成本加倍、停損滑價、逐年往前走、同一天兩招都做。"""
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/ver/s1'); sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/ver/s2')
from vol import *
import shorts as Q
f=lambda s:f'{s[0]:+.1f}/{s[1]:.1f}/{s[2]:.2f}'; H=V>=.015
print('1) 拿掉各自賺最多的 k 筆（40 萬、100 萬）')
for k in(0,5,10,20):
    o=[]
    for cap in(4e5,1e6):
        for X in(.02,X2(V)): p=pnl(cap,X)[0].copy(); j=np.argsort(-p)[:k]; p[j]=0; o.append(f(stat(p)))
    print(f'   拿掉 {k:2d} 筆：40 萬 現行 {o[0]} → 新 {o[1]}｜100 萬 {o[2]} → {o[3]}')
ix={d:i for i,d in enumerate(Q.dates)}
def redo(t,kk,slm,cost=.00025,slp=0.):
    i=ix[t['d']] if t['kind']=='g' else ix[t['nd']]; a,b=Q.DAY[i] if t['kind']=='g' else Q.NGT[i]; A=t['A']; d=t['s']; base=600 if t['kind']=='g' else (-150 if Q.dst(t['d']) else -90)+30
    m=np.searchsorted(Q.key[a:b],base+kk,side='right')+a; end=(np.searchsorted(Q.key[a:b],809 if i in Q.sett else 824,side='right')+a) if t['kind']=='g' else b
    if m>=end: return 0.
    e=Q.O[m]; x,w=Q.run(m,end,e,d,slm*A,1.5*A if t['kind']=='g' else None); x=(Q.C[end-1] if t['kind']=='g' else Q.do[i]) if x is None else (x-d*slp*A if w=='停損' else x); return ((x/e-1)*d-cost)*e/A
print('2) 晚幾分鐘才下單（平均 ATR；40 萬帳戶）')
for kk in(0,1,2,3,5,10,15):
    r=np.array([redo(t,kk,.75) for t in ALL]); rs=np.array([redo(t,kk,.5) for t in ALL]); print(f'   晚 {kk:2d} 分：gap10 高 {r[KG&H].mean():+.3f} 低 {r[KG&~H].mean():+.3f}｜night 高 {r[~KG&H].mean():+.3f} 低 {r[~KG&~H].mean():+.3f}｜40 萬 現行 {f(stat(pnl(4e5,.02,r=r,rs=rs)[0]))} → 新 {f(stat(pnl(4e5,X2(V),r=r,rs=rs)[0]))}｜100 萬 {f(stat(pnl(1e6,.02,r=r,rs=rs)[0]))} → {f(stat(pnl(1e6,X2(V),r=r,rs=rs)[0]))}')
print('3) 成本×2、停損滑價 0.05 ATR、晚 2 分，三個一起')
r=np.array([redo(t,2,.75,.0005,.05) for t in ALL]); rs=np.array([redo(t,2,.5,.0005,.05) for t in ALL]); print(f'   40 萬 {f(stat(pnl(4e5,.02,r=r,rs=rs)[0]))} → {f(stat(pnl(4e5,X2(V),r=r,rs=rs)[0]))}｜100 萬 {f(stat(pnl(1e6,.02,r=r,rs=rs)[0]))} → {f(stat(pnl(1e6,X2(V),r=r,rs=rs)[0]))}')
print('4) 逐年往前走：每年初只用以前『全部日子』的資料，高波動平均比低波動好才用新規則；門檻也用過去最好的 t 挑')
YY=np.array([t['y'] for t in ALL]); TH=np.arange(.01,.0251,.0025); al={k:[t for t in B if t['kind']==k] for k in('g','n')}; W1=np.full(len(V),.02); W2=W1.copy(); log=[]
for y in range(2016,2027):
    for k in('g','n'):
        P=[t for t in al[k] if t['y']<y]; j=(YY==y)&(KG==(k=='g'))
        if len(P)<60: continue
        v=np.array([t['v'] for t in P]); q=np.array([t['r'] for t in P]); d=lambda th:(q[v>=th].mean()-q[v<th].mean())/(q[v>=th].var()/(v>=th).sum()+q[v<th].var()/(v<th).sum())**.5 if (v>=th).sum()>=15 and (v<th).sum()>=15 else -9
        if d(.015)>0: W1[j]=X2(V[j])
        b=max(TH,key=d); log.append((y,k,round(d(.015),1),f'{b*100:.2f}%'))
        if d(b)>0: W2[j]=X2(V[j],b)
print('   ',log)
for cap in(4e5,1e6): print(f'   {cap/1e4:.0f} 萬 現行 {f(stat(pnl(cap,.02)[0]))}｜門檻固定 1.5%、過去成立才用 {f(stat(pnl(cap,W1)[0]))}｜門檻也用過去挑 {f(stat(pnl(cap,W2)[0]))}｜一直用 {f(stat(pnl(cap,X2(V))[0]))}')
print('5) 同一個交易日兩招都做'); from collections import Counter
c=Counter(t['d'] for t in ALL); d2=[d for d,n in c.items() if n==2]; pn=pnl(4e5,X2(V))[0]; po=pnl(4e5,.02)[0]; g=lambda p:[sum(p[i] for i in range(len(ALL)) if ALL[i]['d']==d) for d in d2]
print(f'   {len(d2)} 天；其中波動≥1.5% {sum(1 for d in d2 if next(t["v"] for t in ALL if t["d"]==d)>=.015)} 天；40 萬最差的一天 現行 {min(g(po))*100:.1f}% → 新 {min(g(pn))*100:.1f}%；連續 5 個交易日最差：',end='')
for p in(po,pn): z=np.zeros(len(DAYS)); np.add.at(z,IDX,p); print(f' {min(np.convolve(z,np.ones(5),"valid"))*100:.1f}%',end='')
print()
