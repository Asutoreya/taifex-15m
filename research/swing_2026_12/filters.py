from sl import *
print('--- 兩支線上程式原本不一致（12/17 已修）：期貨 z≤−1.5 當天選擇權 z≥1.5'); 
ent2=np.zeros(n,bool)
for j in range(1,n):
    y=D[j-1]; zt=ZT.get(y); zo=ZO.get(y); ent2[j]=(zt is not None and zt>=1.5) or (zo is not None and zo>=1.5 and C[j-1]>MA[j-1])
v,q,tr,_=run(ENT=ent2,exe=1,full=True); line('signals.py 版（頁面）',run()); line('swing.py 版（12/17 修正前）',v); print(len(tr))
d=[(D[j-1],D[j]) for j in range(S0,S1) if ent2[j] and EXT[j]]; print('同一天兩個訊號相反的日子',len(d),d)
print('--- 補倉門檻'); line('不補倉',run(top=0))
for x in(0,.25,.5,.75,1,1.25,1.5,2,3): line(f'補倉 +{x}R',run(topR=x))
print('--- 美股濾網'); 
for s in(-.03,-.04,-.05,-.06,-.07,-.08): line(f'標普 {s} 不進場',run(K=ksize(skip=s)))
for h in(0,.05,.08,.1,.12,.15,.2): line(f'費半 {h} 減半',run(K=ksize(half=h)))
for hs in(0,.25,.5,.75,1): line(f'減半改成 ×{hs}',run(K=ksize(hs=hs)))
Ke=np.mean([ksize(skip=s,half=h) for s in(-.04,-.05,-.06) for h in(.05,.1,.15)],0); Ke=np.where(ksize()==0,0,Ke)
line('濾網門檻取 9 組平均（平滑）',run(K=Ke))
print('--- 放空天數'); 
for d in(1,2,3,4,5): line(f'放空 {d} 天',run(days=d))
