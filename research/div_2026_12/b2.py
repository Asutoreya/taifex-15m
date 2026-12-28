from legs import *
def cc(a,b,n):
    j=pd.concat([a,b],axis=1).dropna(); print(n,'同日 %.2f　前一天的訊號資產→今天報酬 %.2f　相反 %.2f'%(j.iloc[:,0].corr(j.iloc[:,1]),j.iloc[:,0].shift(1).corr(j.iloc[:,1]),j.iloc[:,0].corr(j.iloc[:,1].shift(1))))
for a,b in(('2000','2008'),('2009','2016'),('2017','2024-03')):
    cc(DXY.pct_change()[a:b],-EURX[a:b],'DXY→歐元期貨 '+a); cc(DXY.pct_change()[a:b],DXF[a:b],'DXY→DX期貨 '+a); cc(GSIG.pct_change()[a:b],GOLD[a:b],'GLD→金期 '+a); cc(-TNX.diff()[a:b],BOND[a:b],'殖利率→公債期 '+a)
own=lambda r:(1+r.dropna()).cumprod()
print('訊號改用自己的價格（同一時間點，沒有偷看）')
for n,r,inv,sg in(('金',GOLD,0,None),('美元=−歐元期',-EURX,0,None),('美元=DX期',DXF,0,None),('DXY 現貨',DXY.pct_change(),0,None),('債期',BOND,0,None)):
    x=r.dropna(); x=x[x.abs()<.2]
    for lag in(1,2): print(n,'lag',lag,f(leg(own(x),x,lag=lag,cost=1.5e-4)[0]['2000':'2026']*3**.5))
