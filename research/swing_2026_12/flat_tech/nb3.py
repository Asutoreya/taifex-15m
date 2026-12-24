from v2 import *
from fam2 import _kd
import itertools, time
ks={n:_kd(B60.h,B60.l,B60.c,n)[0] for n in (5,9,14)}; P=list(itertools.product((.15,.2,.25),(570,600,630),(75,80,85),(5,9,14),(.6,.75,.9),(.4,.5,.6),(1.75,2.,2.5))); Y=range(2011,2027)
def yr3(R): x=xr(R); y=YR[DAY[R[:,0].astype(int)]]; return np.array([[(y==q).sum(),x[y==q].sum(),(x[y==q]**2).sum(),(x[y==q]>0).sum()] for q in Y],float)
AL=[];FL=[];O=[]
for th,ka,hi,n,sl,tb,bc in P:
    k=dict(th=th,ka=ka,hi=hi,K=ks[n],sa=sl,sb=sl,tb=tb,bcap=bc); R=sysv(True,**k); x=xr(R); y=YR[DAY[R[:,0].astype(int)]]; eq=np.cumsum(x); O.append((len(x),100*(x>0).mean(),x.mean(),t_(x),(eq-np.maximum.accumulate(np.r_[0,eq])[1:]).min(),*[x[(y>=p)&(y<=q)].mean() for p,q in BL[1:]])); FL.append(yr3(R)); AL.append(yr3(sysv(False,**k)))
O=np.array(O); AL,FL=np.array(AL),np.array(FL); np.savez('nb3.npz',O=O,AL=AL,FL=FL,P=np.array(P)); i0_=P.index((.2,600,80,9,.75,.5,2.))
print('%d 組鄰近參數（只在空手時）；定案排第 %d 名（依 t）'%(len(P),1+(O[:,3]>O[i0_,3]).sum()))
for j,l in ((0,'筆數'),(1,'勝率'),(2,'每筆 ATR'),(3,'t'),(4,'最大回檔'),(5,'2015~18'),(6,'2019~22'),(7,'2023~26')): print('  %-8s 定案 %.3f｜最差 %.3f　10%% %.3f　中位 %.3f　90%% %.3f　最好 %.3f'%(l,O[i0_,j],O[:,j].min(),*np.percentile(O[:,j],[10,50,90]),O[:,j].max()))
print('  三段都賺的比例 %.1f%%；逐年都賺的比例 %.1f%%'%(100*(O[:,5:8]>0).all(1).mean(),100*(FL[:,4:,1]>0).all(1).mean()))
def T(c): n,s,q=c[...,0],c[...,1],c[...,2]; m=s/n; return m/np.sqrt((q/n-m*m)/n)
for lab,base,y0 in (('用全部日子的歷史挑',AL,2014),('用空手日的歷史挑',FL,2018)):
    tot=np.zeros(4); o=[]
    for y in range(y0,2027):
        i=y-2011; h=base[:,:i].sum(1); t=np.where(h[:,0]>60,T(h),-9); b=t.argmax(); r=FL[b,i]
        if r[0]>0: tot+=r; o.append('%d:%+.1f'%(y%100,r[1]))
    n,s,q,w=tot; print(lab,'→ 隔年空手時 %d 筆 勝%.1f%% 每筆 %+.3f t %.1f'%(n,100*w/n,s/n,T(tot)),' '.join(o))
