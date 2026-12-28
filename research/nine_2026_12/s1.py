"""第一輪：每一類的結果（全部日子、前後兩段、空手日、以及「現在的規則那天沒訊號」的新進場）。"""
from base9 import *
P10=px(600); u=ap*IP; A0=gapc(P845,REF,P10,.2); has0=ok&(A0!=0); g0=(P845-REF)/A; flat0=abs(g0)<=.2
e1=ok&(YR<=2018); e2=ok&(YR>=2019)
def row(nm,sd,**k):
    d,s,x,R=go(sd,**k); new=~has0[d]; f=lambda m:one(d[m],x[m])
    print('%-26s'%nm,'全',f(np.ones(len(d),bool)),'｜11-18',f(YR[d]<=2018)[-12:],'19-26',f(YR[d]>=2019)[-12:],'｜空手',f(NOPOS[d]),'‖新',f(new),'前',f(new&(YR[d]<=2018))[-12:],'後',f(new&(YR[d]>=2019))[-12:],'新空手',f(new&NOPOS[d]))
    return d,s,x
TH=(.1,.15,.2,.3)
if __name__=='__main__':
    print('可做的日子',ok.sum(),'有加權資料',(ok&np.isfinite(IO)).sum())
    print('--- A0 現在的規則'); [row(f'A0 θ{t}',gapc(P845,REF,P10,t)) for t in TH]
    print('--- F1 A0＋10:00 也在 09:00 價同側'); [row(f'F1 θ{t}',np.where(np.sign(P10-P900)==gapc(P845,REF,P10,t),gapc(P845,REF,P10,t),0)) for t in TH]
    print('--- A0 但 10:00 在 09:00 價的反側（會被 F1 刪掉的）'); [row(f'A0−F1 θ{t}',np.where(np.sign(P10-P900)==-gapc(P845,REF,P10,t),gapc(P845,REF,P10,t),0)) for t in TH]
    print('--- F2 09:00 期貨 vs 05:00'); [row(f'F2 θ{t}',gapc(P900,REF,P10,t)) for t in TH]
    print('--- F3 08:45→09:00 自己跳'); [row(f'F3 θ{t}',gapc(P900,P845,P10,t)) for t in TH]
    print('--- F4 09:00→10:00 動能'); [row(f'F4 θ{t}',mom(P10,P900,t)) for t in (.1,.2,.3,.4,.5)]
    print('--- X1 加權開盤（第一筆）'); [row(f'X1 θ{t}',gapc(IO,IP,IC('10:00'),t,u)) for t in TH]
    print('--- X1b 加權 09:01'); [row(f'X1b θ{t}',gapc(I1,IP,IC('10:00'),t,u)) for t in (.1,.2,.3,.5)]
    print('--- X2 加權 09:00→10:00 動能（第一筆）'); [row(f'X2 θ{t}',mom(IC('10:00'),IO,t,u)) for t in (.1,.2,.3,.5)]
    print('--- X2b 加權 09:01→10:00'); [row(f'X2b θ{t}',mom(IC('10:00'),I1,t,u)) for t in (.1,.2,.3,.5)]
    # 誘多急殺
    j=[(D0[q],at(q,1,600)[0]) if ok[q] else (-1,-1) for q in ALL]; HI=np.array([H[a:b+1].max() if a>=0 and b>=a else np.nan for a,b in j]); LO=np.array([L[a:b+1].min() if a>=0 and b>=a else np.nan for a,b in j])
    print('--- T1 誘多急殺（最高點先過 φ，10:00 跌破 08:45 開盤 θ）')
    for ph in (.05,.1,.2):
        for t in (0,.1,.2):
            s=np.where(flat0&((HI-P845)/A>ph)&((P10-P845)/A<-t),-1,0)+np.where(flat0&((P845-LO)/A>ph)&((P10-P845)/A>t),1,0); row(f'T1 φ{ph} θ{t}',np.where(abs(s)==1,s,0))
    print('--- T2 09:00 比 08:45 高 φ，10:00 跌破 09:00 價 θ')
    for ph in (0,.05,.1):
        for t in (0,.1,.2):
            b=(P900-P845)/A; q=(P10-P900)/A; row(f'T2 φ{ph} θ{t}',np.where(flat0&(b>ph)&(q<-t),-1,np.where(flat0&(b<-ph)&(q>t),1,0)))
