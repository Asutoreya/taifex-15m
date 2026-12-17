"""拆解最大的幾次回檔：0050、多單、放空各虧多少。"""
from sl import *
DS=['start']+D[S0:S1]
v,q,tr,_=run(full=True); r=ret(v); r0=ret(run(sw=0)); etf=r-r0
kind=np.array(['']*len(r),dtype=object)
long_=np.zeros(len(r),bool)
for t in tr: long_[int(t[0])-S0:int(t[1])-S0+1]=True
w=np.concatenate([[1.],v]); pk=np.maximum.accumulate(w); dd=w/pk-1
for a,b in (('2024-07-11','2024-09-10'),('2026-03-18','2026-03-31'),('2026-06-22','2026-08-04'),('2020-07-30','2020-08-20'),('2023-06-15','2023-09-19')):
    i,j=DS.index(a),DS.index(b); s=slice(i,j); le=np.log1p(r[s])-np.log1p(r0[s]); lf=np.log1p(r0[s]); sh=(q[s]<0)
    print(a,b,'總',round((np.exp(np.log1p(r[s]).sum())-1)*100,1),'0050',round(le.sum()*100,1),'放空日',round(lf[sh].sum()*100,1),'多單',round(lf[~sh].sum()*100,1))
a=run(**dict(mode=1,band=.1,addR=0,lock=0,SW=vs(.01))); w2=np.concatenate([[1.],a])
for x,y in (('2024-07-11','2024-09-10'),('2026-06-22','2026-08-04'),('2020-07-30','2020-08-20')):
    i,j=DS.index(x),DS.index(y); print('建議同期',x,round((w2[j]/w2[i]-1)*100,1))
