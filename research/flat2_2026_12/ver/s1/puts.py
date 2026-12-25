"""抱多單時買價外週賣權當『跳空保險』划不划算（用 7 天隱含波動率＋偏斜估價；沒有真實賣權報價，只是量級）。"""
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/ver/s1')
from acct import *
import pandas as pd
from scipy.stats import norm
v=pd.read_csv('/home/user/miyuz/taifex-vix/data/vix_txo_daily.csv'); dc=[c for c in v.columns if 'date' in c.lower()][0]; print(list(v.columns)); v[dc]=v[dc].astype(str).str[:10]; ivc=[c for c in v.columns if '7' in c][0]; IV={d:x for d,x in zip(v[dc],v['vix7'].fillna(v['vix30'])) if x==x and x>0}
R_,tx,_=rules(start=S0,end=S1,small=True); A=A2(R_,tx,S0); ds=[a[0] for a in A]; r=np.array(daily(A)); C={b['d']:b['c'] for b in tx}; O={b['d']:b['o'] for b in tx}
lev=np.array([max(0.,a[2]*10*C[a[0]]/(a[1]*4e9)) for a in A])
def bs(S,K,T,s): d1=(np.log(S/K)+.5*s*s*T)/(s*T**.5); return K*norm.cdf(-(d1-s*T**.5))-S*norm.cdf(-d1)
i0=next(i for i,d in enumerate(ds) if d in IV)
for otm,sk in ((.05,1.25),(.07,1.4),(.10,1.6)):
    cost=np.zeros(len(ds)); pay=np.zeros(len(ds)); n=0
    for i in range(i0,len(ds)-1):
        if lev[i]<=.05 or ds[i] not in IV: continue
        s=IV[ds[i]]; s=s/100 if s>2 else s; T1,T2=6/365,5/365; S_1,S_2=C[ds[i]],C[ds[i+1]]; K=S_1*(1-otm)     # 每天換成新的 6 天、價外 otm 的賣權（買賣價差另計 5%）
        p1=bs(S_1,K,T1,s*sk)/S_1; s2=(IV.get(ds[i+1],s*100)); s2=s2/100 if s2>2 else s2; p2=bs(S_2,K,T2,s2*sk)/S_1; pay[i+1]=lev[i]*(p2-p1*1.0)-lev[i]*p1*.01; n+=1
    m=np.arange(len(ds))>=i0; a,b=r[m],r[m]+pay[m]; f=lambda x:((np.prod(1+x)**(252/len(x))-1)*100,sh(x),mdd(x)); print(f'價外 {otm*100:.0f}%（IV×{sk}）：抱單 {n} 天，保費淨損益 一年 {pay[m].sum()/(m.sum()/252)*100:+.1f}% 淨值；帳戶 沒買',np.round(f(a),2),'有買',np.round(f(b),2))
