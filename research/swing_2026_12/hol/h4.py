"""每個交易日都當成「開盤買進、照規則的停損（初始 2ATR、收盤後移動 3ATR）」來算，看買進日的類型差多少。
每個日期只算一次（1998～2026，約 7,000 筆），對照組＝同一季裡的其他買進日；標準誤用「每季一格」的方法算（重疊的單不會灌水）。"""
from cal import *
HOLD=20   # 抱單上限（天）：規則的單中位數約 10 天，放 20 天看完整段
def sim(i,dirn=1,hold=HOLD):
    e=o[i]; a=at[i-1]; s=e-dirn*2*a; best=h[i] if dirn>0 else l[i]; mae=0.; n=0
    for j in range(i,min(len(o),i+hold)):
        # 開盤就越過停損
        if j>i and dirn*(o[j]-s)<=0: x=o[j]; mae=min(mae,dirn*(x-e)/a); return dirn*(x-e)/(2*a),mae/2,j-i+1,1
        lo=l[j] if dirn>0 else h[j]
        if dirn*(lo-s)<=0: mae=min(mae,dirn*(s-e)/a); return dirn*(s-e)/(2*a),mae/2,j-i+1,1
        mae=min(mae,dirn*(lo-e)/a); best=max(best,h[j]) if dirn>0 else min(best,l[j]); s=max(s,best-3*at[j]) if dirn>0 else min(s,best+3*at[j])
    return dirn*(c[j]-e)/(2*a),mae/2,j-i+1,0
I=[i for i in range(21,len(o)-HOLD) if at[i-1]==at[i-1]]
def table(dirn,hold,lab):
    X=np.array([sim(i,dirn,hold) for i in I]); d1=np.array([(dirn*(c[i]-o[i])/(2*at[i-1])) for i in I]); on=np.array([dirn*(o[i+1]-c[i])/(2*at[i-1]) for i in I])
    q=np.array([D_[i][:4]+str((int(D_[i][5:7])-1)//3) for i in I]); idx=np.array(I)
    nx=np.array([between(D_[i],D_[i+1]) for i in I],dtype=object); g=nx[:,0].astype(int); nu=nx[:,1].astype(int); ea=nx[:,2].astype(bool); ex=nx[:,3].astype(int); wd=WD[idx]; pg=G[idx]; pn=NU[idx]; pe=EA[idx]; px=EXP[idx]
    def grp(name,m,ctl):
        # 每季：這類的平均 − 同季對照組的平均，再對各季平均（以筆數加權）
        d=[];w=[]
        for k in np.unique(q[m]):
            a=X[m&(q==k),0]; b=X[ctl&(q==k),0]
            if len(b): d.append(a.mean()-b.mean()); w.append(len(a))
        d=np.array(d);w=np.array(w,float);mu=(d*w).sum()/w.sum(); se=np.sqrt((w**2*(d-mu)**2).sum())/w.sum()
        print('  %-26s %5d次 平均%+.3fR 勝率%3.0f%% 停損%3.0f%% ｜過程中最多賠 平均%.2fR 碰到-1R以下 %.1f%% ｜比同季其他天 %+.3fR（t%4.1f）｜當天%+.3f 隔夜%+.3f'%(name,m.sum(),X[m,0].mean(),100*(X[m,0]>0).mean(),100*X[m,3].mean(),X[m,1].mean(),100*(X[m,1]<-1.05).mean(),mu,mu/se,d1[m].mean(),on[m].mean()))
    print('\n==',lab,'（最多抱 %d 天）'%hold); allm=np.ones(len(I),bool); norm=(g==1)&(nu==1)&~ea
    grp('全部',allm,allm)
    for w_ in range(5): grp('週'+'一二三四五'[w_]+'買',wd==w_,wd!=w_)
    grp('買完隔天照常',norm,~norm); grp('買完是一般週末',(g==3)&(ex==1)&(nu==1),norm); grp('買完是 2～3 天平日假',(g<=3)&(ex>1),norm); grp('買完是 4～5 天連假',(g>=4)&(g<=5),norm); grp('買完是 ≥6 天長假',g>=6,norm)
    grp('買完當晚美股休市',(nu==0),norm); grp('  平日、只有美股休',(nu==0)&(g==1),norm); grp('  週末＋美股也休',(nu==0)&(g==3)&(ex==1),norm); grp('買完當晚美股提早收',(ea)&(ex==1)&(nu==1),norm); grp('台股放假、美股照開≥2場',nu>=2,norm); grp('台美都放、美股只開≤1場(≥4天)',(g>=4)&(nu<=1),norm)
    pn1=(pg==1)&(pn==1)&~pe
    grp('買進前一晚美股休市',pn==0,pn1); grp('買進前一晚美股提早收',pe&(px==1)&(pn==1),pn1); grp('連假後第一天買(≥4天)',pg>=4,pn1); grp('週一買(一般週末後)',(pg==3)&(px==1)&(pn==1),pn1)
if __name__=='__main__':
    table(1,20,'每天都做多'); table(1,5,'每天都做多'); table(-1,2,'每天都放空')
