"""只看高波動（ATR20 ÷ 指數 > 2%）的日子：1,092 種方法裡有沒有特別適合現在的？同樣用亂丟方向校正。"""
from fast import *
import warnings, collections; warnings.filterwarnings('ignore')
names,off,I,S_,D_,X,E,F_=load(); ap=lag(Dd.atr20)/PC*100; m60=lag(sma(Dd.c,60))
@njit(parallel=True,cache=True)
def tsub(off,I,S_,D_,X,E,ok,eps,nc):
    M=len(off)-1; T=np.full((M,nc,4),np.nan)
    for m in prange(M):
        for k in range(nc):
            busy=-1; n=0; s1=0.; s2=0.; w=0
            for j in range(off[m],off[m+1]):
                if not ok[D_[j]] or I[j]<=busy: continue
                q=1 if S_[j]*eps[D_[j]]>0 else 0; x=X[j,k,q]; busy=E[j,k,q]; n+=1; s1+=x; s2+=x*x; w+=x>0
            if n>1: mu=s1/n; v=(s2/n-mu*mu)*n/(n-1); T[m,k,0]=n; T[m,k,1]=mu; T[m,k,2]=mu/np.sqrt(v/n) if v>0 else 0; T[m,k,3]=w/n
    return T
for lab,ok in (('ATR%>2 全部日子',ap>2),('ATR%>2 且季線下',(ap>2)&(PC<=m60)),('ATR%≤2 全部日子',ap<=2)):
    ok=np.nan_to_num(ok).astype(np.bool_); print('\n==',lab,ok.sum(),'天')
    T=tsub(off,I,S_,D_,X,E,ok,np.ones(ND,np.int64),NC); mn=30 if ok.sum()<600 else 150; f=lambda T:np.nanmedian(np.where(T[:,:,0]>=mn,T[:,:,2],np.nan),1); real=f(T); nul=[]
    for k in range(300): nul.append(np.nanmax(f(tsub(off,I,S_,D_,X,E,ok,np.random.default_rng(k).choice(np.array([-1,1]),ND),NC))))
    nul=np.array(nul); print('亂丟方向時最好的 t（16 組中位）：50/95% =',np.percentile(nul,[50,95]).round(2)); o=np.argsort(-np.nan_to_num(real,nan=-9))
    for m in o[:14]: k=CB.index((.75,.5)); k2=CB.index((.5,1.5)); print('  t %.2f p %.2f %-34s n%4d .75/.5 勝%2.0f%% %+.3f ｜.5/1.5 勝%2.0f%% %+.3f'%(real[m],(nul>=real[m]).mean(),names[m][1],T[m,k,0],100*T[m,k,3],T[m,k,1],100*T[m,k2,3],T[m,k2,1]))
    print('  最差：',' ／ '.join('%s(%.1f)'%(names[m][1],real[m]) for m in np.argsort(np.nan_to_num(real,nan=9))[:8]))
    g=collections.defaultdict(list)
    for m,(a,n) in enumerate(names):
        if np.isfinite(real[m]): g[a].append(real[m])
    print('  家族 t 中位',' '.join('%s %.1f'%(a,np.median(v)) for a,v in g.items()))
    for key in ('跳空＋確認|>0.1|09:05','60分K全|KD高檔鈍化順勢|隔日收','60分K全|布林外順勢|隔日收','隔夜單|月線上做多','布林外逆勢'):
        for m in [i for i,n in enumerate(names) if n[1]==key]: print('   ',key,'t中位 %.2f'%real[m])
