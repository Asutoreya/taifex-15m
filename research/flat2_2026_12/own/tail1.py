import pandas as pd,numpy as np
st=pd.read_csv('pack/state.csv'); st['tx']=np.nan
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/w')
from px import *
c=pd.Series(day_c,index=DATES).ffill(); r=c.pct_change(); o=pd.Series(day_o,index=DATES); st['tx']=st.date.map(r); st['gap']=st.date.map(o/c.shift(1)-1)
print('規則帳戶最慘 15 天'); print(st.sort_values('rule').head(15)[['date','state','rule','rule_small','tx','gap']].round(4).to_string(index=False))
print('台指單日跌超過 4% 的日子，規則在做什麼'); x=st[st.tx<=-.04]; print(x[['date','state','rule','rule_small','tx','gap']].round(4).to_string(index=False)); print(x.groupby('state').agg(n=('tx','size'),rule=('rule','mean'),tx=('tx','mean')).round(4))
for a,g in st.groupby('state'): print(a,len(g),'平均日報酬 %.3f%% 標準差 %.2f%% 最差 %.1f%% 合計 %.1f%%'%(g.rule.mean()*100,g.rule.std()*100,g.rule.min()*100,g.rule.sum()*100),'｜1.5倍 最差 %.1f%%'%(g.rule_small.min()*100))
