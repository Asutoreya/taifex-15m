"""外資淨部位在結算日前後有沒有機械性跳動？結算落在 5 天視窗內的進場訊號有沒有比較差？"""
import sys,os
RB='/tmp/claude-0/s/639170154110/scratchpad/rb/'; os.environ['OLDF']='/tmp/claude-0/s/639170154110/scratchpad/w/oldf'
sys.path.insert(0,RB+'research/swing_2026_12/health'); sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/w')
from common import *; import pandas as pd, json
from px import DATES,DIX,SETT,day_o,day_c,PA,ND,tstat
net=pd.Series({d:r['net'] for d,r in OLD.items()}).sort_index(); ch=net.diff(); sd60=ch.rolling(60).std().shift(1); u=(ch/sd60); sset=set(np.array(DATES)[SETT]); ds=list(net.index); pos={d:i for i,d in enumerate(ds)}
rel=pd.Series(np.nan,index=ds)
for s_ in sset:
    if s_ in pos:
        for k in range(-5,6):
            j=pos[s_]+k
            if 0<=j<len(ds): rel.iloc[j]=k
g=pd.DataFrame({'u':u,'abs':u.abs(),'rel':rel}).dropna(subset=['u']); print('單日變化（標準差單位），以結算日為 0：'); print(g.groupby('rel').agg(n=('u','size'),平均=('u','mean'),絕對值=('abs','mean')).round(2).T.to_string()); print('其他日子 平均 %.2f 絕對值 %.2f'%(g[g.rel.isna()].u.mean(),g[g.rel.isna()]['abs'].mean()))
z=pd.Series({**ZTL,**ZT}).sort_index(); inwin=pd.Series({d:any(ds[j] in sset for j in range(max(0,pos[d]-4),pos[d]+1)) for d in z.index if d in pos})
o=pd.Series(day_o,index=DATES); atr=pd.Series(PA,index=DATES); rows=[]
for d,v in z.items():
    if d not in DIX or DIX[d]+1>=ND: continue
    i=DIX[d]
    for h in (5,10,20):
        if i+1+h<ND: rows.append((d,v,h,(day_o[i+1+h]-day_o[i+1])/PA[i+1],bool(inwin.get(d,False))))
q=pd.DataFrame(rows,columns=['d','z','h','r','win'])
for lab,m in (('z≥1.5',q.z>=1.5),('z≤−1.5',q.z<=-1.5),('全部',q.z==q.z)):
    for h in (5,10,20):
        a=q[m&(q.h==h)]; print(lab,h,'天後 ATR：視窗含結算',len(a[a.win]),round(a[a.win].r.mean(),2),'｜不含',len(a[~a.win]),round(a[~a.win].r.mean(),2))
T=[]
for s_ in('old','new'): T+=json.load(open(P_+'pack/trades_%s.json'%s_) if False else open('/tmp/claude-0/s/639170154110/scratchpad/w/pack/trades_%s.json'%s_))['txL']
print('交易欄位',list(T[0].keys())[:30]); idx={d:i for i,d in enumerate(DATES)}
rr=[]
for t in T:
    i=idx[t['entryDate']]; sig=DATES[i-1]; R=t.get('R',t.get('r')); rr.append((sig,bool(inwin.get(sig,False)),R))
rr=pd.DataFrame(rr,columns=['sig','win','R']); print(rr.groupby('win').R.agg(['size','mean','median','sum']).round(2)); print('勝率',rr.groupby('win').R.apply(lambda x:(x>0).mean()).round(2).to_dict())
