"""空手日的當沖：早盤跳空單（線上）、雜訊區突破抱到收盤、兩者重疊，按狀態拆。"""
from noise2 import *
import json
from eng import DATES,DAY,ND
P,Vw,ref,prev,atr,atrp,ok,LF,FL,Y=tx_panel('day'); atrp=np.nan_to_num(atrp,nan=.01); M=states(Y)
def gap10(th=.2,k=74,sl=.75,tp=1.5,cost=.00025):
    """08:45 開盤 vs 05:00 差 > th ATR，10:00 還在開盤價同側 → 順勢，停損 sl、停利 tp，13:44 出。用分鐘收盤近似停損（保守：看收盤價）"""
    out=[]
    for d in range(ND):
        if not ok[d]: continue
        g=(ref[d]-prev[d])/atr[d]; p=P[d,k]
        if abs(g)<=th or np.isnan(p): continue
        s=np.sign(g)
        if (p-ref[d])*s<=0: continue
        e=p; x=np.nan; kx=298
        for j in range(k+1,299):
            q=P[d,j]
            if np.isnan(q): continue
            if (q-e)*s<=-sl*atr[d]: x=q; kx=j; break
            if (q-e)*s>=tp*atr[d]: x=q; kx=j; break
            x=q; kx=j
        out.append((d,int(s),e,x,k,kx))
    return out
def tab(o):
    r={}
    for k,m in M.items():
        n,a,sh,w=dstat(o,atrp,.00025,m&ok); r[k]=f'{n}/{a:+.3f}/{sh:.2f}'
    return r
G=gap10(); rows={'跳空單(線上)':tab(G)}
for step,look,mult in((15,14,1.),(15,14,1.5),(15,30,1.5),(30,14,1.5),(15,14,2.),(5,14,1.5)): rows[f'雜訊區 每{step}分 {look}天 ×{mult} 抱到收盤']=tab(run(P,Vw,ref,prev,atr,look,mult,step,30,298,0,0.,0.,ok))
print('格式：筆數/每筆ATR/日夏普'); print(pd.DataFrame(rows).T[['舊季線下','空手_15to18','空手_18to22','空手_22to26','空手','抱0050','有部位','季線下全部']].to_string())
# 重疊與合併（空手）
N=run(P,Vw,ref,prev,atr,14,1.5,15,30,298,0,0.,0.,ok); m=M['空手']&ok; f=lambda o:{int(a[0]):a for a in o if m[int(a[0])]}
g,n=f(G),f(N); both=set(g)&set(n); print('空手日',m.sum(),'跳空單',len(g),'雜訊單',len(n),'同一天都有',len(both),'同方向',sum(g[d][1]==n[d][1] for d in both))
r=lambda a:(a[1]*(a[3]/a[2]-1)-.00025)/atrp[int(a[0])]
for lab,S_ in(('只有跳空',set(g)-both),('只有雜訊',set(n)-both),('都有:跳空',both)): v=[r((g if lab!='只有雜訊' else n)[d]) for d in S_]; print(lab,len(v),np.mean(v).round(3),'t%.2f'%(np.mean(v)/np.std(v)*len(v)**.5))
v=[r(n[d]) for d in both]; print('都有:雜訊',len(v),np.mean(v).round(3))
