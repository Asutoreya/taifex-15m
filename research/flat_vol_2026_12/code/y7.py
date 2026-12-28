"""口數／濾網方案換成帳戶 %（不複利），早盤＋夜盤，逐年；同樣平均風險的固定比例當對照；整數口版本"""
from y4 import *
import pandas as pd
QG,QN=g2(mask=NOPOS),n2(mask=NF); YY=list(range(2015,2027)); PXN=38000.
def frac(q,f): r,s,x=q; return x/.75*f(r,s)                       # 停損 0.75 ATR＝賠 f
F={'現行 固定2%':lambda r,s:np.full(len(r),.02),'高3%/低1.5%(界1.5%)':lambda r,s:np.where(AP[r]>=1.5,.03,.015),'只縮低波動：<1.2%→1%':lambda r,s:np.where(AP[r]<1.2,.01,.02),'只縮低波動：<1.5%→1%':lambda r,s:np.where(AP[r]<1.5,.01,.02),
 '比例 min(2%,2%×ATR/1.5)':lambda r,s:.02*np.minimum(1,AP[r]/1.5),'比例 min(2%,2%×ATR/2)':lambda r,s:.02*np.minimum(1,AP[r]/2),'<1.0%不做':lambda r,s:np.where(AP[r]<1.,0,.02),'<1.2%不做':lambda r,s:np.where(AP[r]<1.2,0,.02),'<1.5%不做':lambda r,s:np.where(AP[r]<1.5,0,.02)}
def rep(l,a,b):
    A=pd.Series(a).groupby(YR[QG[0]]).sum().reindex(YY).fillna(0)*100; B=pd.Series(b).groupby(YR[QN[0]]).sum().reindex(YY).fillna(0)*100; T=A+B
    z=np.r_[a,b]; o=np.argsort(np.r_[QG[0],QN[0]-.5],kind='stable'); e=np.cumsum(z[o]); dd=(e-np.maximum.accumulate(np.r_[0,e])[1:]).min()*100
    print('%-26s 每年%+.1f%% 回落%.1f%% 報酬/回落%.2f 夏普%.2f | 賠錢年 早%d 夜%d 合計%d 最差年%.1f |'%(l,T.sum()/11.53,dd,T.sum()/11.53/-dd,z.sum()/11.53/(z.std()*(len(z)/11.53)**.5),(A<-1e-9).sum(),(B<-1e-9).sum(),(T<-1e-9).sum(),T.min()),' '.join('%+.0f'%v if abs(v)>=10 else '%+.1f'%v for v in T)); return A,B,T
if __name__=='__main__':
    for l,f in F.items(): A,B,_=rep(l,frac(QG,f),frac(QN,f))
    A,B,_=rep('現行',frac(QG,F['現行 固定2%']),frac(QN,F['現行 固定2%'])); print('早',A.round(1).tolist()); print('夜',B.round(1).tolist())
    print('\n換規則（固定 2%）')
    f2=F['現行 固定2%']
    def alt(l,qg,qn,f=f2):
        global QG,QN; o=(QG,QN); QG,QN=qg,qn; rep(l,frac(qg,f),frac(qn,f)); QG,QN=o
    sel=lambda q,m:tuple(v[m] for v in q); lv=~((AP[QG[0]]<1.2)&(QG[1]>0))
    alt('早盤低波動不做多',sel(QG,lv),QN); alt('早盤門檻 .15',g2(th=.15,mask=NOPOS),QN); alt('早盤門檻 .3',g2(th=.3,mask=NOPOS),QN)
    # 整數口
    print('\n整數口（指數固定 38,000）：先 .75 再 .5 ATR')
    G5,N5=g2(sl=.5,mask=NOPOS),n2(sl=.5,mask=NF)
    def lots(q,q5,cap,f):
        r,s,x=q; a=PXN*AP[r]/100; R=f(r,s); k=np.floor(cap*R/(.75*a*10)+1e-9); k5=np.floor(cap*R/(.5*a*10)+1e-9); return np.where(k>=1,k*x,np.where(k5>=1,k5*q5[2],0))*a*10/cap
    for cap in (4e5,6e5,1e6):
        print('資金 %.0f 萬'%(cap/1e4))
        for l in ('現行 固定2%','高3%/低1.5%(界1.5%)','只縮低波動：<1.2%→1%','只縮低波動：<1.5%→1%','比例 min(2%,2%×ATR/1.5)','<1.2%不做'): rep(l,lots(QG,G5,cap,F[l]),lots(QN,N5,cap,F[l]))
    # 低波動濾網和門檻的穩定度：全部日子（和空手無關），舊／新／外國
    import itertools
    a,n=g2(),n2()
    for l,q in (('早盤全部日',a),('夜盤全部晚上',n)):
        for th in (1.,1.2,1.5): m=AP[q[0]]<th; print(l,'ATR%%<%.1f'%th,desc(q[2][m]),'｜以上',desc(q[2][~m]))
    B=pd.read_pickle('/tmp/w/cache/fgap.pkl'); B=B[(B.sl==.75)&(B.g>.2)].copy(); B['q']=B.groupby('mk').ap.rank(pct=True)
    print('外國 波動低1/3：多 %+.3f 空 %+.3f ｜其他：多 %+.3f 空 %+.3f'%tuple(B[c&(B.s==s)].x.mean() for c in (B.q<1/3,B.q>=1/3) for s in (1,-1)))
    dm=B.groupby('mk').apply(lambda z:pd.Series({'高-低':z[z.q>=2/3].x.mean()-z[z.q<1/3].x.mean(),'毛差':(z[z.q>=2/3].x+.025/z[z.q>=2/3].ap).mean()-(z[z.q<1/3].x+.025/z[z.q<1/3].ap).mean()})); print(dm.round(3).T.to_string(),dm.mean().round(3).to_dict())
