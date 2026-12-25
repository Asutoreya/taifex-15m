"""定案夜盤單（美股開盤 30 分、>0.15 ATR、停損 0.75、隔天 08:45 出、週一～四、完全空手）疊到帳戶；逐年；優勢打對折；目前資金的整數口。"""
from combo import *
FN=np.load('FN.npy'); wk=np.array([(dt.date.fromisoformat(DATES[d])-dt.date.fromisoformat(DATES[max(d-1,0)])).days for d in range(ND)])==1; NM=FN&wk
def nt(sl=.75,m0=30,th=.15,mask=NM): return trade(m0,th,sl,0.,'open',mask=mask)
if __name__=='__main__':
    dN,xN,rN,RN=nt(); dA,RA=gap_trades(NF); xA=ret(RA)/AP[dA]
    line('夜盤單 定案',(dN,xN,rN,RN),NM); 
    for sl in(.5,): line('夜盤單 停損.5',nt(sl),NM)
    y=YR[dN]; print('夜盤 逐年 ATR',{int(q):(round(float(xN[y==q].sum()),2),int((y==q).sum())) for q in np.unique(y)}); f=F[dA]; yy=YR[dA]; print('早盤(完全空手) 逐年',{int(q):(round(float(xA[f&(yy==q)].sum()),2),int((f&(yy==q)).sum())) for q in np.unique(yy[f])})
    k=mk=0
    for v in xN: k=k+1 if v<0 else 0; mk=max(mk,k)
    print('夜盤最多連賠',mk,'最差',xN.min().round(2),'最好',xN.max().round(2),'做多 %.3f(%d) 做空 %.3f(%d)'%(xN[RN[:,2]>0].mean(),(RN[:,2]>0).sum(),xN[RN[:,2]<0].mean(),(RN[:,2]<0).sum()),'成本4bp %.3f 6bp %.3f'%((ret(RN,.0004)/AP[dN]).mean(),(ret(RN,.0006)/AP[dN]).mean()))
    for dl in(1,3,5,10,15): o=trade(30,.15,.75,0.,'open',mask=NM,delay=dl); print('  晚%d分進 %.3f 勝率%.0f%%'%(dl,o[1].mean(),(o[1]>0).mean()*100),end='；')
    print()
    for risk in(.015,.02,.03):
        for hv in(0,1):
            a,_=daily_tr(dA,RA,risk,hair=hv*xA.mean()/2); n_,ln=daily_tr(dN,RN,risk,hair=hv*xN.mean()/2); print(f'--- 停損一次賠 {risk*100:.1f}%{"（優勢打對折）" if hv else ""} 夜盤平均倍數 {ln.mean():.2f}'); rep('早盤（現有）',a); rep('夜盤單獨加',n_); rep('早盤＋夜盤',a+n_)
    # 整數口：今天指數 38,000、ATR 1,444（3.8%）與平常 ATR 1.3%
    PX=38000.
    for cap in(3e5,4.5e5,6e5,1e6,2e6):
        out=[]
        for risk in(.02,.03):
            for atrpct in('歷史','現在3.8%'):
                pn=0;n1=0;q0=0;ls=[]
                for d,x,x5 in zip(dN,xN,nt(.5)[1]):
                    a=(AP[d] if atrpct=='歷史' else .038)*PX
                    for k_,v in((.75,x),(.5,x5)):
                        q=int(cap*risk/(k_*a*10)+1e-9)
                        if q>=1: pn+=q*10*a*v; n1+=1; ls.append(q); break
                    else: q0+=1
                out.append(f'風險{risk*100:.0f}% {atrpct}：做得到{n1}/{n1+q0} 平均{np.mean(ls) if ls else 0:.1f}口 一年{pn/9.6/1e4:+.1f}萬({pn/9.6/cap*100:+.1f}%)')
        print('資金%4.0f萬'%(cap/1e4),'｜'.join(out))
