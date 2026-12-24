from kd2 import *
def gapsig(th=.1,k=545):
    a=A[DD]; g=(dO[DD]-REF[DD])/a; p=cl(DD,1,k); s=np.where((abs(g)>th)&(sg(p-dO[DD])==sg(g)),sg(g),0).astype(int); i=nx(DD,1,k); m=(s!=0)&(i>=0); return i[m],s[m],END[DD][m]
def daily(R,cost=COST):
    """每筆損益記在出場那天（ATR 單位）"""
    x=xr(R,cost); o=np.zeros(ND); np.add.at(o,DAY[R[:,1].astype(int)],x); return o
if __name__=='__main__':
    kb=kd2(); ga=gapsig()
    for fl in (False,True):
        print('\n','只在規則空手時' if fl else '全部日子'); RB=trades(kb[0],kb[1],.5,1.5,kb[2],fl); RB2=trades(kb[0],kb[1],.75,.5,kb[2],fl); RA=trades(ga[0],ga[1],.75,1.5,ga[2],fl)
        for nm,R in (('B 60分K動能 .5/1.5',RB),('B 60分K動能 .75/.5',RB2),('A 跳空確認09:05 .75/1.5',RA)): print('%-24s'%nm,desc(R))
        a,b,b2=daily(RA),daily(RB),daily(RB2); m=(YR>=2015) if fl else YR>=2011; print('每日損益相關 A-B %.2f　A-B2 %.2f'%(np.corrcoef(a[m],b[m])[0,1],np.corrcoef(a[m],b2[m])[0,1]))
        for nm,x in (('A',a),('B',b),('B2',b2),('A+B 各一份',a+b),('A+B2 各一份',a+b2)):
            x=x[m]; eq=np.cumsum(x); dd=(eq-np.maximum.accumulate(np.r_[0,eq])[1:]).min(); y=YR[m]; ys=np.array([x[y==q].sum() for q in np.unique(y)]); print('  %-12s 年化夏普 %.2f　每年 %+.1f ATR　最大回檔 %.1f ATR　賺錢年 %d/%d　最差年 %+.1f'%(nm,x.mean()/x.std()*245**.5,x.mean()*245,dd,(ys>0).sum(),len(ys),ys.min()))
        # 合成一個部位：先來先做，手上有單就不再進
        i=np.r_[kb[0],ga[0]]; s=np.r_[kb[1],ga[1]]; e=np.r_[kb[2],ga[2]]; tag=np.r_[np.zeros(len(kb[0])),np.ones(len(ga[0]))]
        for (sb,tb),(sa,ta) in (((.5,1.5),(.75,1.5)),((.75,.5),(.75,.5)),((.5,1.5),(.5,1.5)),((.75,.5),(.75,1.5))):
            sl=np.where(tag==0,sb,sa); tp=np.where(tag==0,tb,ta); f,kn=flat_at(i); mm=(f&kn) if fl else np.ones(len(i),bool); ii,ss,ee,sl_,tp_=i[mm],s[mm],e[mm],sl[mm],tp[mm]; ee=force(ii,ee) if fl else ee; ok=(ee>ii)&np.isfinite(A[DAY[ii]]); R=run(ii[ok],ss[ok],sl_[ok]*A[DAY[ii[ok]]],tp_[ok]*A[DAY[ii[ok]]],ee[ok]); print('  一個部位先來先做 B%s A%s'%((sb,tb),(sa,ta)),desc(R))
        # 同方向／反方向時
        ib=RB[:,0].astype(int); db=DAY[ib]; gs=np.zeros(ND); 
        gd=(dO-REF)/A; gs=np.where(abs(gd)>.1,np.sign(gd),0); dayses=SES[ib]==1; sm=dayses&(gs[db]==RB[:,2]); op=dayses&(gs[db]==-RB[:,2]); no=dayses&(gs[db]==0); x=xr(RB)
        for nm,q in (('日盤進場、同當天跳空',sm),('日盤進場、反當天跳空',op),('日盤進場、沒跳空',no),('夜盤進場',~dayses)): print('  B：%-14s %4d筆 勝%4.1f%% %+.3f t%4.1f'%(nm,q.sum(),100*(x[q]>0).mean(),x[q].mean(),t_(x[q])))
