from v2 import *
for sa in (.35,.5,.75,1.):
    for fl in (True,False):
        R=sysv(fl,use='A',sa=sa); ap=APD[DAY[R[:,0].astype(int)]]; m=ap>2; print('A 停損',sa,'空手' if fl else '全部',desc(R),'‖ ATR%>2',desc(R[m]))
R=sysv(use='A'); d=DAY[R[:,0].astype(int)]; x=xr(R); sgn=R[:,2]; 
# 換成點數與最差單
pt=sgn*(R[:,4]/R[:,3]-1)*100; print('A 每筆報酬率：平均 %.3f 中位 %.3f 最差 %.2f 最好 %.2f'%(pt.mean(),np.median(pt),pt.min(),pt.max()))
# 13:44 出場前的最大不利（ATR）
adv=R[:,6]/(A[d]/R[:,3]); print('A 進場後最大不利 ATR：中位 %.2f 90%% %.2f'%(np.median(adv),np.percentile(adv,10)))
# 前半年份／後半年份的 A（全部日子）逐年
RA=sysv(False,use='A'); y=YR[DAY[RA[:,0].astype(int)]]; xa=xr(RA); print('A 全部日子逐年',' '.join('%d:%+.1f(%d)'%(q%100,xa[y==q].sum(),(y==q).sum()) for q in range(2011,2027)))
RB=sysv(False,use='B'); y=YR[DAY[RB[:,0].astype(int)]]; xb=xr(RB); print('B 全部日子逐年',' '.join('%d:%+.1f(%d)'%(q%100,xb[y==q].sum(),(y==q).sum()) for q in range(2011,2027)))
# 獨立資料：1998～2010 只有日K，跳空>0.2 ATR20 開盤順勢、收盤出
import pandas as pd
D=pd.read_pickle('old_daily.pkl'); tr=np.maximum(D.h-D.l,np.maximum(abs(D.h-D.pc),abs(D.l-D.pc)))/D.pc; a=tr.rolling(20).mean().shift(1)*D.pc; g=(D.o-D.pc)/a; s=np.sign(g)
for th in (.1,.2,.3):
    m=(abs(g)>th)&a.notna(); q=D[m]; e=q.o; sd=s[m]; aa=a[m]; stop=e-sd*.75*aa; w=np.where(sd>0,q.l,q.h); hit=sd*(w-stop)<=0; out=np.where(hit,stop,q.cl); r=(sd*(out/e-1)-.00025)*e/aa
    for p,q_ in (('1998-07-01','2011-01-01'),('2011-01-01','2017-05-15')): v=r[(q.date>=p)&(q.date<q_)]; print('日K 跳空>%.1f（不確認、開盤進）'%th,p,q_,'%d 筆 勝%.1f%% %+.3f t %.1f'%(len(v),100*(v>0).mean(),v.mean(),t_(v.to_numpy())))
