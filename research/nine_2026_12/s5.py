"""最像樣的幾個候選疊在現規則上（空手日）：合計筆數、每筆、總和、最大回落、分年、成本加倍、晚進場。"""
from base9 import *
P10=px(600); I10=IC('10:00'); u=ap*IP; a0=gapc(P845,REF,P10,.2); mdd=lambda x:(np.cumsum(x)-np.maximum.accumulate(np.r_[0,np.cumsum(x)])[1:]).min()
def show(nm,s,**k): d,_,x,R=go(s,mask=NOPOS,**k); print('  %-34s'%nm,one(d,x),'總和 %+.1f 回落 %.1f ATR'%(x.sum(),mdd(x))); return d,x
cand={'09:00 期貨跳空 >.2（F2）':gapc(P900,REF,P10,.2),'09:00→10:00 期貨動能 >.2（F4）':mom(P10,P900,.2),'09:00→10:00 期貨動能 >0':mom(P10,P900,0),'加權第一筆跳空 >.2（X1）':gapc(IO,IP,I10,.2,u),'加權 09:01 跳空 >.2（X1b）':gapc(I1,IP,I10,.2,u),'加權第一筆→10:00 >.2（X2）':mom(I10,IO,.2,u),'加權第一筆→10:00 >0':mom(I10,IO,0,u),'加權 09:01→10:00 >0':mom(I10,I1,0,u)}
print('現規則'); show('A0',a0); show('A0 成本加倍',a0,cost=2*COST)
for n,s in cand.items():
    nw=np.where(a0==0,np.where(np.isfinite(s),s,0),0); print(n); show('只看新增的',nw); show('新增的，成本加倍',nw,cost=2*COST); show('新增的，晚 5 分',nw,delay=5); show('新增的，晚 15 分',nw,delay=15); show('現規則＋新增',np.where(a0!=0,a0,nw)); d,x=show('換掉現規則（單獨用）',s)
    d,_,x,_=go(nw,mask=NOPOS); y=YR[d]; print('   新增的分年 '+' '.join('%d:%+.1f(%d)'%(q%100,x[y==q].sum(),(y==q).sum()) for q in np.unique(y)),'拿掉最好 5 筆 %+.3f'%np.sort(x)[:-5].mean())
