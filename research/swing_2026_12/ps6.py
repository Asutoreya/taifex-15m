"""核對：2020/2、2025/2 兩次逐日手算；大波段有幾次；現有的散戶放空規則接到幾次；晚幾天才發現的條件。"""
from ps5 import *
print('=====')
big=[]
for (x,nx) in B:
    e=T['o'][x+2]; lo=T['l'][x+2:nx].min(); drop=(e-lo)/e*100
    if drop>=8: big.append((T['d'][x],round(drop,1),round(path(T,x,'只用移動停損',nx,ZT)[0],1),[k for k in ('VIX>20','VIX>25','10 年債 60 日升 >0.4','HYG/LQD<60 日均','MOVE 在 60 日均上','台指<季線','標普<50 日均') if bool(c1(k)(x+1))],round(VIX.at(T['d'][x+1]),1),round(TNX.at(T['d'][x+1]),2)))
print('回補後還跌 8% 以上：',len(big),'/',len(B)); [print(b) for b in big]
R_,tx,sx=rules(end='2026-12-17'); print('散戶放空',[(t['entryDate'],t['exitDate'],t['pct']) for t in R_['txS'][1]])
x=next(x for x,nx in B if T['d'][x]=='2020-02-21'); e=T['o'][x+2]; st=min(T['o'][x]+2*T['a'][x-1],T['l'][x:x+2].min()+3*T['a'][x+1]); ext=T['l'][x:x+2].min(); print('手算 2020：回補價',e,T['d'][x+2])
for i in range(x+2,x+40):
    if T['h'][i]>=st: p=max(st,T['o'][i]); print('碰停損',T['d'][i],round(p),'賺%',round((e-p)/e*100,1)); break
    ext=min(ext,T['l'][i]); st=min(st,ext+3*T['a'][i])
r=np.array([path(T,x,'只用移動停損',nx,ZT)[0] for x,nx in B]); print('全部續抱 41 次合計%',r.sum().round(1),'最好兩次',np.sort(r)[-2:].round(1),'其餘 39 次合計',np.sort(r)[:-2].sum().round(1),'賠錢次數',(r<0).sum())
f=FB['VIX>25']; print('VIX>25 逐筆',[(T['d'][B[i][0]],RB[i][6].round(1)) for i in np.where(f)[0]]); f=FB['10 年債 60 日升 >0.4']; print('利率上升 逐筆',RB[f][:,6].round(1))
S.post_runs=patched(c1('VIX>25'),'只用移動停損')
