"""『波動大的時候順勢單比較好』拿到 8 個外國指數上檢查（2005～2020/5）：ATR% 高於／低於自己到當天為止的中位數（至少 250 天），兩種進場、三個確認時間；以天為單位平均。"""
from gb import *
QS={k:load(k) for k in NM}; f=lambda x:'%4d %+.3f t%4.1f'%(len(x),x.mean(),tstat(x.values)) if len(x)>5 else '-'
def hv(Q):
    ap=pd.Series(Q[8]/Q[7],index=Q[0]); md=ap.expanding(250).median().shift(1); return (ap>md).where(md.notna())
HV={k:hv(Q) for k,Q in QS.items()}; tot=[]
for mode,m0,th in (('A',75,.2),('A',75,.1),('A',60,.2),('A',30,.2),('A',45,.3),('B',30,.15),('B',60,.2),('B',75,.25)):
    hi=[];lo=[];row=[]
    for k,Q in QS.items():
        x,s=run(Q,mode,m0,th); q=HV[k].reindex(x.index); a,b=x[q==True],x[q==False]; hi.append(a.rename(k)); lo.append(b.rename(k)); row.append('%s %+.3f/%+.3f'%(NM[k],a.mean(),b.mean()))
    H=pd.concat(hi,axis=1).mean(axis=1); L=pd.concat(lo,axis=1).mean(axis=1); se=(H.var()/len(H)+L.var()/len(L))**.5; tot.append(H.mean()-L.mean()); print(mode,m0,th,'高波動',f(H),'｜低波動',f(L),'｜差 %+.3f t%.1f'%(H.mean()-L.mean(),(H.mean()-L.mean())/se),'｜各國 高/低',' '.join(row))
print('8 種進場的差 中位 %+.3f'%np.median(tot))
