"""只把多單（微台）改成夜盤開盤賣，放空 2 天照隔天開盤；另外看進場也夜盤就買。正2 一律 09:00。"""
exec(open(__file__.replace('cr16','cr15')).read().split("# 帳戶")[0].replace("print('=====')",""))
import inspect, live_backtest as LB
src=inspect.getsource(LB.account)
a="        eq+=q*mult*(o-p['c'])\n"; assert a in src
src=src.replace(a,"        eq+=q*mult*((NX.get(d,o) if cur and cur['exitDate']==d and '停損' not in cur['why'] else o)-p['c'])\n",1)
b="            cur=ent[d]; q,e2=buy(cur['lev'],o); eq-=q*cost*mult+e2*.0005\n"; assert b in src
src=src.replace(b,b+"            eq+=q*mult*(o-NE.get(d,o))\n",1)
exec(src,LB.__dict__)
print('=====')
M=10*36915/10700; NX={}; NE={}
for t in R_['txL'][1]:
    if t['why']!='碰到停損' and t['exitDate']<='2026-12-14':
        N=nopen(t['exitDate']); NX[t['exitDate']]=N or 0
        if not N: NX.pop(t['exitDate'])
ents=[t['entryDate'] for t in R_['txL'][1]]
E_={d:nopen(d) for d in ents if d<='2026-12-14' and nopen(d)}
print('出場可換',len(NX),'進場可換',len(E_),'／',len(ents))
for lab,nx,ne in (('現在：隔天 08:45',{},{}),('只有賣：夜盤就賣',NX,{}),('只有買：夜盤就買',{},E_),('買賣都夜盤',NX,E_)):
    LB.NX,LB.NE=nx,ne
    r=[st(LB.account(R_,tx,mult=M,cap=c)) for c in (4e5,8e4)]
    print(f"{lab:14s}｜40 萬 {r[0]['fin']:6.0f}萬 年化 {r[0]['cagr']:5.1f}% 回檔 {r[0]['dd']:5.1f}%｜8 萬 {r[1]['fin']/5:5.0f}萬 年化 {r[1]['cagr']:5.1f}%")
# 每筆差多少：夜盤開到隔天開盤（ATR）
d1=[(TX[ix[d]]['o']-n)/TX[ix[d]-1]['atr'] for d,n in NX.items()]; d2=[(TX[ix[d]]['o']-n)/TX[ix[d]-1]['atr'] for d,n in E_.items()]
print('賣：夜盤開→隔天開 平均 %+.2f ATR，前後兩半 %+.2f / %+.2f'%(np.mean(d1),np.mean(d1[:len(d1)//2]),np.mean(d1[len(d1)//2:])))
print('買：夜盤開→隔天開 平均 %+.2f ATR，前後兩半 %+.2f / %+.2f，往上 %.0f%%'%(np.mean(d2),np.mean(d2[:len(d2)//2]),np.mean(d2[len(d2)//2:]),np.mean(np.array(d2)>0)*100))
