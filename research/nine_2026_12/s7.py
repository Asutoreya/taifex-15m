"""README 表格用：全部日子的新增單、T1 成本加倍。"""
from base9 import *
P10=px(600); I10=IC('10:00'); u=ap*IP; a0=gapc(P845,REF,P10,.2); b=at(ALL,1,600); HI=np.array([H[D0[i]:b[i]+1].max() if ok[i] else np.nan for i in ALL]); LO=np.array([L[D0[i]:b[i]+1].min() if ok[i] else np.nan for i in ALL]); fl=abs((P845-REF)/A)<=.2
T1=np.where(fl&((HI-P845)/A>.1)&((P10-P845)/A<-.1),-1,0)+np.where(fl&((P845-LO)/A>.1)&((P10-P845)/A>.1),1,0)
f=lambda s,**k:(lambda r:one(r[0],r[2]))(go(np.where(a0==0,np.where(np.isfinite(s),s,0),0),**k))
for n,s in (('F2',gapc(P900,REF,P10,.2)),('F4>0',mom(P10,P900,0)),('F4>.2',mom(P10,P900,.2)),('X2>0',mom(I10,IO,0,u)),('X2b>0',mom(I10,I1,0,u)),('X1',gapc(IO,IP,I10,.2,u)),('T1',T1),('T1 只做空',np.where(T1<0,-1,0))): print('%-10s'%n,'空手',f(s,mask=NOPOS),'加倍',f(s,mask=NOPOS,cost=2*COST),'全部',f(s))
