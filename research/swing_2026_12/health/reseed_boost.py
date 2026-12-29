"""連買加大上線（2026/12/30）後換健康檢查基準：2018/8～2026/12 重算（舊的 2015～2018 外資期貨資料沒有放在這個 repo，那一段沿用原本的數字）。
health.csv 已經記的列不改；health_parts.csv 只補新的一欄 boost。用法：python health/reseed_boost.py <輸出資料夾>"""
import sys, os, json, math; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'))
OUT=os.path.abspath(sys.argv[1])
from live_backtest import *
import health as H
from concurrent.futures import ProcessPoolExecutor
P2,P3='2018-08-20','2026-12-23'; fnew,onew=foreign.load(R+'data/foreign.csv'),opt_foreign.load(R+'data/opt_foreign.csv')
TX=S.add_ma([dict(b) for b in TX],200,'ma200'); FL=H.filters(TX,SPX,SOX,VIX)
def job(k):
    if k=='d': return H.decompose(TX,ES,FL['all'],fnew,onew,P2,P3)
    if k=='d0': return H.no_boost(lambda:H.decompose(TX,ES,FL['all'],fnew,onew,P2,P3))
    return H.parts(TX,ES,FL,fnew,onew,P2,'2026-12-28')
if __name__=='__main__':
    with ProcessPoolExecutor(3) as Q: x,x0,(b1,p1)=Q.map(job,['d','d0','p'])
    base=json.load(open(R+'data/health_base.json',encoding='utf-8')); yr=lambda v:round(float(np.mean(v))*25200,1); shp=lambda v:round(float(np.mean(v)/np.std(v,ddof=1)*252**.5),2)
    def summ(z,a,b):
        j=[i for i,d in enumerate(z['dates']) if a<=d<=b]; g=lambda f:np.array([f(i) for i in j]); q={'rule':g(lambda i:z['rule'][i]),'env':g(lambda i:z['env'][i]),'sig':g(lambda i:z['nb'][i]-z['env'][i]),'par':g(lambda i:z['rule'][i]-z['nb'][i])}
        return {**{k:yr(v) for k,v in q.items()},'sharpe':{k:shp(v) for k,v in q.items()},'days':len(j)}
    PER=[('2018/8～2021',P2,'2021-12-31'),('2022～2024','2022-01-01','2024-12-31'),('2025～2026','2025-01-01',P3),('2018/8～2026/12',P2,P3)]
    for n,a,b in PER: s0=summ(x0,a,b); assert s0==base['sum'][n],(n,s0,base['sum'][n]); base['sum'][n]=summ(x,a,b); print(n,'以前',{k:s0[k] for k in('rule','env','sig','par')},'現在',{k:base['sum'][n][k] for k in('rule','env','sig','par')},s0['sharpe'],base['sum'][n]['sharpe'])
    for k,_ in H.PARTS:
        old=base['parts'].get(k,[None]*4); base['parts'][k]=[old[0]]+[yr([v for d,v in p1[k].items() if a<=d<=b]) for n,a,b in PER[:3]]; print(k,old,'→',base['parts'][k])
    base['made']='2026-12-29'; base['note']='連買加大上線後重算 2018/8 以後；2015/6～2018/8 沿用 2026/12/23 的數字（沒有連買加大）'
    json.dump(base,open(os.path.join(OUT,'health_base.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=1)
    pr=H.load_log(R+'data/health_parts.csv')
    for q in pr: q['boost']=round(p1['boost'].get(q['date'],0.)*100,3)
    H.save_log(os.path.join(OUT,'health_parts.csv'),['date']+[k for k,_ in H.PARTS],pr); print('列',len(pr),pr[-1])
    s1=[a-b for a,b in zip(x['nb'],x['env'])]; s0=[a-b for a,b in zip(x0['nb'],x0['env'])]; c1,c0=H.confidence(s1),H.confidence(s0); print('把握度 末',c1[-1],c0[-1],'差最多',max(abs(a-b) for a,b in zip(c1,c0)),'最低',min(c1),min(c0))
