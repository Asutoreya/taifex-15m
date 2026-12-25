"""早盤逆勢單：(1) 劑量反應：把後段走勢分 8 格看 08:45→10:00；(2) 整片參數的中位數；(3) 整批平移檢定（把訊號整段移開 60～1,300 天，保留 08:45 後走勢的結構）；(4) 真正的原因是『後段走勢』還是『整晚走勢』或『跳空』：同時放進迴歸；(5) 扣掉最好 5 筆、成本加倍、晚 1／5／15 分鐘進場。"""
from rev1 import *
rng=np.random.default_rng(11); late=(nc-nC[a,u+89])/PA; full=(nc-nO[a,u])/PA; pre=(nC[a,u+89]-PC)/PA; gap=(day_o-nc)/PA; y75=(dC[:,74]-day_o)/PA; y60=(dC[:,59]-day_o)/PA; g=ok&np.isfinite(late)&np.isfinite(y75)&np.isfinite(pre)&np.isfinite(gap)
print('(1) 後段走勢（美開+90→05:00，ATR）分格 → 08:45→10:00 平均（ATR，毛）')
for lo,hi in ((-9,-.7),(-.7,-.5),(-.5,-.35),(-.35,-.2),(-.2,-.1),(-.1,.1),(.1,.2),(.2,.35),(.35,.5),(.5,.7),(.7,9)): m=g&(late>=lo)&(late<hi); print('   %+.2f～%+.2f %4d %+.3f t%4.1f｜沒台指 %+.3f (%d)'%(lo,hi,m.sum(),y75[m].mean(),tstat(y75[m]),y75[m&NOPOS].mean(),(m&NOPOS).sum()))
KS=(30,60,90,120,150,180); TH=(.3,.35,.4,.45,.5,.6); EX=(29,44,59,74,89,104,134)
def table(mask,roll=0):
    T=[]
    for k in KS:
        mv=(nc-nC[a,u+k-1])/PA; mv=np.where(ok,mv,np.nan)
        if roll: v=mv[idx]; mv=np.full(ND,np.nan); mv[idx]=np.roll(v,roll)
        for th in TH:
            m=ok&mask&(abs(mv)>th)&np.isfinite(mv); s=-np.sign(mv[m])
            for ex in EX: x=s*Y[ex][m]-CC[m]; T.append((len(x),x.mean(),tstat(x)))
    return np.array(T)
idx=np.flatnonzero(ok); Y={ex:(dC[:,ex]-day_o)/PA for ex in EX}; CC=COST*day_o/PA
for lab,mk in (('全部',np.ones(ND,bool)),('沒台指',NOPOS),('空手',FLAT),('抱0050',NOPOS&~FLAT),('有台指',~NOPOS&np.array([d>='2017-05-16' for d in DATES])),('季線下',BELOW),('季線上',~BELOW)):
    T=table(mk); null=np.array([np.median(table(mk,int(r))[:,2]) for r in rng.integers(60,len(idx)-60,120)]) if lab in('全部','沒台指','空手') else None
    print('(2)',lab,'252 組：正的 %.0f%% 平均中位 %+.3f t 中位 %.2f 最大 %.1f'%(100*(T[:,1]>0).mean(),np.median(T[:,1]),np.median(T[:,2]),T[:,2].max()),'' if null is None else '｜平移檢定 p=%.3f（假的 t 中位 95 分位 %.2f）'%((null>=np.median(T[:,2])).mean(),np.percentile(null,95)))
X=np.c_[late,pre,gap]; 
for lab,mk in (('全部',g),('沒台指',g&NOPOS),('17-21',g&(YR<=2021)),('22-26',g&(YR>=2022))):
    A_=np.c_[np.ones(mk.sum()),X[mk]]; b,*_=np.linalg.lstsq(A_,y75[mk],rcond=None); e=y75[mk]-A_@b; V=np.linalg.inv(A_.T@A_); H=V@(A_.T*e**2)@A_@V; print('(4)',lab,'迴歸 08:45→10:00 對 後段 %+.3f(t%.1f) 前段(13:45→美開+90) %+.3f(t%.1f) 跳空 %+.3f(t%.1f)'%tuple(v for i in (1,2,3) for v in (b[i],b[i]/H[i,i]**.5)))
