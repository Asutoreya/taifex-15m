"""跨市場：季線上才抱，波動大時降權重（x＝過去 ATR% 中位數×0.75，只用當時以前的資料）vs 固定權重（同平均曝險）。"""
from ood import *
res=[]
for start in(None,):
    for nm,rows in F.items():
        O_,H_,L_,C_,A_,ma=prep(rows); m=len(C_); ap=A_/C_; w0=(C_>ma(60)).astype(float)
        med=np.full(m,np.nan)
        for i in range(320,m): med[i]=np.median(ap[20:i+1][::5])
        for mult in(.6,.75,.9,1.1):
            wt=np.where(np.isnan(med),0,w0*np.minimum(1,mult*med/ap))
            def pnl(w):
                r=np.zeros(m)
                for i in range(321,m):
                    w1=w[i-1]; w2=w[i-2]   # 收盤決定，隔天開盤換
                    r[i]=(1+w2*(O_[i]/C_[i-1]-1))*(1+w1*(C_[i]/O_[i]-1))-1-abs(w1-w2)*.0005
                return r[321:]
            base_=np.where(np.isnan(med),0,w0); a=pnl(wt); avg=wt[321:].sum()/max(base_[321:].sum(),1); b=pnl(base_); c=pnl(base_*avg)
            f=lambda z:((np.prod(1+z)**(252/len(z))-1)*100, z.mean()/z.std()*252**.5, (lambda e:(e/np.maximum.accumulate(e)-1).min()*100)(np.cumprod(np.append(1,1+z))))
            res.append((nm,mult,avg)+f(a)+f(b)+f(c))
for mult in(.6,.75,.9,1.1):
    X=[r for r in res if r[1]==mult]; print('門檻＝中位數×',mult); 
    if mult==.75:
        for r in X: print(f'  {r[0]:14s} 平均權重{r[2]:.2f} 波動調整 {r[3]:5.1f}%/Sh{r[4]:.2f}/DD{r[5]:.0f} ｜全額 {r[6]:5.1f}%/{r[7]:.2f}/{r[8]:.0f} ｜同平均曝險固定權重 {r[9]:5.1f}%/{r[10]:.2f}/{r[11]:.0f}')
    Y_=np.array([r[2:] for r in X]); print('   Sharpe 比全額好',(Y_[:,2]>Y_[:,5]).sum(),'/',len(X),'平均差',(Y_[:,2]-Y_[:,5]).mean().round(3),'｜回檔比全額小',(Y_[:,3]>Y_[:,6]).sum(),'平均少',(Y_[:,3]-Y_[:,6]).mean().round(1),'｜回檔比同曝險固定權重小',(Y_[:,3]>Y_[:,9]).sum(),'平均少',(Y_[:,3]-Y_[:,9]).mean().round(1),'｜年化比全額',(Y_[:,1]-Y_[:,4]).mean().round(2))
