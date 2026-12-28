from y0 import *
for l,q in (('早盤',G),('夜盤',N),('早盤全部日',GA),('夜盤全部晚上',NA)): print(desc(q[2],l))
f=lambda q:pd.Series(q[2]).groupby(YR[q[0]])
T=pd.DataFrame({'gN':f(G).size(),'gSum':f(G).sum(),'gWin':f(G).apply(lambda v:(v>0).mean()*100),'gRet%':pd.Series(G[2]*(PA/PC)[G[0]]*100).groupby(YR[G[0]]).sum(),'nN':f(N).size(),'nSum':f(N).sum(),'nWin':f(N).apply(lambda v:(v>0).mean()*100),'gAllN':f(GA).size(),'gAllMean':f(GA).mean(),'nAllN':f(NA).size(),'nAllMean':f(NA).mean()})
T['sum']=T.gSum.fillna(0)+T.nSum.fillna(0)
AP=PA/PC*100; T['ATR%']=pd.Series(AP).groupby(YR).mean(); T['ATR%g']=pd.Series(AP[G[0]]).groupby(YR[G[0]]).mean(); T['ATR%n']=pd.Series(AP[N[0]]).groupby(YR[N[0]]).mean()
print(T.round(2).to_string())
for l,q in (('早盤',G),('夜盤',N)):
  x=q[2]; y=YR[q[0]]; w=x>0; print(l,'平均賺%.2f 賠%.2f sd%.2f'%(x[w].mean(),x[~w].mean(),x.std()))
  # 年份差異是不是超過運氣：打亂年份
  rng=np.random.default_rng(1); ys=np.unique(y); st=lambda v:(np.array([v[y==k].sum() for k in ys]))
  F=lambda v:sum((y==k).sum()*(v[y==k].mean()-v.mean())**2 for k in ys)
  P=np.array([ (lambda v:(F(v),(st(v)<0).sum()))(rng.permutation(x)) for _ in range(5000)]); neg=(st(x)<0).sum()
  print('  年份數',len(ys),'賠錢年',neg,'；打亂年份：賠錢年平均 %.1f、≥這麼多的機率 %.2f；年間差異 p %.2f'%(P[:,1].mean(),(P[:,1]>=neg).mean(),(P[:,0]>=F(x)).mean()))
