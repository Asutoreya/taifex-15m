"""為什麼台指有、外國沒有？比較「走勢會不會延續」：變異數比（>1＝延續、<1＝拉回）。"""
from kd2 import *
import fx_b, pandas as pd
def vr(r,q):
    r=r[np.isfinite(r)]; r=r-r.mean(); s1=(r**2).mean(); c=np.cumsum(np.r_[0,r]); rq=c[q:]-c[:-q]; v=(rq**2).mean()/(q*s1); n=len(r)
    # 異質變異穩健標準誤（Lo-MacKinlay）
    th=0; r2=r**2
    for k in range(1,q): th+=(2*(q-k)/q)**2*(r2[k:]*r2[:-k]).sum()/(r2.sum()**2)
    return v,(v-1)/th**.5
b=B60; lr=np.r_[np.nan,np.diff(np.log(b.c))]; y=YR[b.day]
print('台指 60 分K（日＋夜）報酬的變異數比；括號是 z 值')
for p,q_ in ((2011,2014),(2015,2017),(2018,2020),(2021,2023),(2024,2026),(2017,2026),(2011,2026)):
    m=(y>=p)&(y<=q_); print(p,q_,'  '.join('%d根 %.2f(%.1f)'%(k,*vr(lr[m],k)) for k in (2,3,5,10,19)))
d=b.ses==1; bd=Bars(60,'day'); lrd=np.r_[np.nan,np.diff(np.log(bd.c))]; print('只看日盤 60 分K（含隔夜跳空）','  '.join('%d根 %.2f(%.1f)'%(k,*vr(lrd,k)) for k in (2,3,5,10,15)))
D=np.log(Dd.c[np.isfinite(Dd.c)]); r=np.diff(D); yy=YR[np.isfinite(Dd.c)][1:]
for p,q_ in ((2011,2026),(2011,2018),(2019,2026)): m=(yy>=p)&(yy<=q_); print('日K',p,q_,'  '.join('%d天 %.2f(%.1f)'%(k,*vr(r[m],k)) for k in (2,3,5,10)))
print('\n外國指數 60 分K')
for x in fx_b.M:
    q=fx_b.prep(x); c=np.log(q[9]); r=np.diff(c); yy=pd.to_datetime(q[5][q[11]]*60*10**9).year.to_numpy()[1:]; print('%-5s'%q[0],'  '.join('%d根 %.2f(%.1f)'%(k,*vr(r[yy>=2008],k)) for k in (2,3,5,10,19)))
o=pd.read_pickle('old_daily.pkl'); r=np.log(o.cl/o.pc).to_numpy(); yy=o.date.dt.year.to_numpy()
for p,q_ in ((1998,2001),(2002,2005),(2006,2010),(1998,2010)): m=(yy>=p)&(yy<=q_); print('台指日K',p,q_,'  '.join('%d天 %.2f(%.1f)'%(k,*vr(r[m],k)) for k in (2,3,5,10)))
# 訊號後的平均走勢
i0,s,e,j=kd2(); a=A[DAY[i0]]; print('\nKD 衝過 80／跌破 20 之後，順方向平均走了幾 ATR（毛）；t'); 
f,kn=flat_at(i0)
for nm,m in (('全部',np.ones(len(i0),bool)),('空手',f&kn),('2017/5 後夜盤進場',(SES[i0]==0)),('日盤進場',(SES[i0]==1)),('2011-2016',YR[DAY[i0]]<=2016)):
    o_=[]
    for h in (30,60,120,240,480,720,1140,1500,2280): q=np.minimum(i0+h,N-1); x=np.clip(s*(C[q]-O[i0])/a,-3,3); x=x[m&np.isfinite(a)]; o_.append('%d分 %+.3f(%.1f)'%(h,x.mean(),t_(x)))
    print('%-14s'%nm,m.sum(),'  '.join(o_))
