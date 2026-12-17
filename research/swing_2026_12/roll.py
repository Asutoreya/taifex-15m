"""用 FinMind 各契約日K找出 tx_1d 每天用的是哪個月份，算換月價差。"""
from data import *
import collections, json, numpy as np
T=tx_rows(); D=sorted(T)
day=collections.defaultdict(dict)
for r in csv.DictReader(open(W+'fm_txd/fm_tx_daily.csv')):
    if r['futures_id']!='TX' or r['trading_session']!='position' or '/' in r['contract_date'] or 'W' in r['contract_date']: continue
    day[r['date']][r['contract_date']]=(float(r['open']),float(r['max']),float(r['min']),float(r['close']),float(r['volume']))
use={}; miss=[]
for d in D:
    if d<'2008-01-01' or d not in day: miss.append(d); continue
    b=[k for k,v in day[d].items() if abs(v[0]-T[d][0])<1.01 and abs(v[3]-T[d][3])<1.01]
    if not b: b=[k for k,v in day[d].items() if abs(v[3]-T[d][3])<1.01]
    use[d]=min(b) if b else None
print('沒資料',miss[-5:],len(miss),'對不上',[(d,T[d],sorted(day[d].items())[:2]) for d in use if use[d] is None][:5],sum(v is None for v in use.values()))
rolls=[]; prev=None
for d in D:
    u=use.get(d)
    if u and prev and u!=prev[1]:
        y=prev[0]; o=day[y].get(prev[1]); nw=day[y].get(u)
        rolls.append((d,prev[1],u,nw[3]-o[3] if nw and o else None,o[3] if o else None))
    if u: prev=(d,u)
R_=[r for r in rolls if r[0]>='2018-08']
print(len(R_)); print(R_[:8],R_[-8:])
by=collections.defaultdict(float)
for r in R_: by[r[0][:4]]+=r[3]/r[4]*100
print({k:round(v,2) for k,v in by.items()})
json.dump({r[0]:r[3] for r in rolls},open('rolls.json','w'))
