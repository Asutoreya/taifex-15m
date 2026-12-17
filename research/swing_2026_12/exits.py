from eng import *
print('--- 停損'); 
for k0 in(1.5,2,2.5,3): 
    for tr in(2,2.5,3,3.5,4): line(f'初始{k0} 移動{tr}',run(k0=k0,tr=tr))
print('--- 賺多之後收緊移動停損')
for g in(1,2,3,4):
    for t2 in(1.5,2,2.5): line(f'最高賺到{g}R後移動停損 {t2}ATR',run(trg=g,tr2=t2))
print('--- 停利一部分')
for g in(1,1.5,2,3):
    for f in(.25,.33,.5): line(f'{g}R 出 {f}',run(tpR=g,tpf=f))
print('--- 帳戶回檔煞車')
for x in(.05,.08,.1,.12,.15):
    for f in(.25,.5,.75): line(f'回檔>{x} 新單×{f}',run(ddx=x,ddf=f))
