import pandas as pd,numpy as np
d=pd.read_pickle('/tmp/claude-0/s/639170154110/scratchpad/prop/cache/spread.pkl'); d['y']=d.date.str[:4].astype(int)
for c in ('tick','rev_med','rev_mean','roll'): d[c+'%']=d[c]/d.px*100
pd.set_option('display.width',220)
IX=['TX','MTX','TE','TF','XIF','T5F','GTF','ZEF','ZFF','UDF','SPF','UNF','UKF','TJF','GDF','TGF','BRF','RTF','RHF','XEF','XJF','XBF','XAF','SHF','SOF','BTF','E4F','F1F','NYF','OAF']
for per,(a,b) in {'11-16':(2011,2016),'17-19':(2017,2019),'20-23':(2020,2023)}.items():
    g=d[(d.y>=a)&(d.y<=b)]; q=g.groupby(['prod','ses']).agg(days=('ntr','size'),ntr=('ntr','median'),vol=('vol','median'),px=('px','median'),tick=('tick%','median'),revmed=('rev_med%','median'),revmean=('rev_mean%','median'),roll=('roll%','median')).round(4)
    print(per); print(q[q.index.get_level_values(0).isin(IX)].to_string())
g=d[(d.y>=2020)&(d.ses=='d')&(~d['prod'].isin(IX))]; q=g.groupby('prod').agg(days=('ntr','size'),ntr=('ntr','median'),vol=('vol','median'),px=('px','median'),tick=('tick%','median'),revmed=('rev_med%','median'),revmean=('rev_mean%','median'),roll=('roll%','median')).round(3).sort_values('vol',ascending=False); print('個股期 20-23'); print(q.head(50).to_string())
