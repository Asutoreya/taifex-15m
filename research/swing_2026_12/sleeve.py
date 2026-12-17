from sl import *
line('現行',run())
for nn in(1,3,5,10,20): line(f'0050：近{nn}天外資 z≤−1.5 就不抱',run(SW=bear(nn)))
line('0050：上一個極端訊號是偏空就不抱',run(SW=lastx()))
for x in(.0075,.01,.0125,.015,.0175): line(f'0050 波動調整 {x}',run(SW=vs(x)))
for nn in(3,5,10): line(f'波動1% ＋ 近{nn}天偏空不抱',run(SW=vs(.01,w=bear(nn))))
for cp in(1.5,2.): 
    for x in(.01,.015,.02): line(f'空手部位可到{cp}倍(正2/微台) {x}/ATR%',run(SW=vs(x,cp)))
for m in(40,60,80,100): line(f'均線{m}＋波動1%',run(SW=vs(.01,w=mak(m))))
for m in(40,60,80,100): line(f'均線{m}＋波動1.25%',run(SW=vs(.0125,w=mak(m))))
print('--- 合併'); 
for b in(.05,.1,.15):
    line(f'補槓桿{b}',run(mode=1,band=b,addR=0)); line(f'補槓桿{b}＋0050波動1%',run(mode=1,band=b,addR=0,SW=vs(.01))); line(f'補槓桿{b}＋0050波動1.25%',run(mode=1,band=b,addR=0,SW=vs(.0125)))
    line(f'補槓桿{b}＋0050波動1.25%＋散戶空',run(mode=1,band=b,addR=0,SW=vs(.0125),rs=1,ks=2))
