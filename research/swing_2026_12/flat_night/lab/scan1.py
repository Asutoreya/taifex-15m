"""第一輪大掃描：每個標的 × 每個單一標的策略，在四種日子算成績：
A 真的完全空手（2015/6～2026/12，587 天）；B 真的沒有台指部位；C 舊的代理空手（1998～2015/6，加權在季線下）；D 1998 以來全部日子。
部位調到年波動 15%（前 40 天波動，倍數最多 3），成本每邊用標的的基點數；遮罩邊界的進出也算成本。"""
from masks import *; from sig import library
import sys, pickle, time
P,O,rf=pd.read_pickle('panel.pkl'); s=load_state(); t,up=tw_ma(60); tx=pd.read_pickle('tx.pkl')
P['TX']=tx.r; 
BP=dict(SPX=2,IXIC=2,SOX=4,GLD=2,TLT=4,IEF=3,HYG=6,LQD=5,EEM=5,XLU=4,XLP=4,USMV=5,EWT=6,N225=3,KS11=3,HSI=4,SSE=6,DXY=2,TX=2)
FB=dict(f_SILVER=4,f_PLAT=6,f_PALLAD=10,f_COPPER=4,f_CRUDE_W=4,f_GAS_US=8,f_HEATOIL=6,f_CORN=6,f_WHEAT=6,f_SOYBEAN=4,f_SUGAR11=6,f_COFFEE=6,f_COCOA=8,f_COTTON=6,f_LIVECOW=5,f_LEANHOG=8,f_US2=1,f_US5=1,f_US10=1,f_US20=2,f_BUND=1,f_BTP=2,f_JGB=1,f_EUR=1,f_GBP=1,f_JPYf=1,f_AUD=1,f_CAD=1,f_CHF=1,f_MXP=3,f_VIX=25,f_BITCOIN=10,f_DAX=2,f_EUROSTX=2,f_HANG=3,f_GOLD=2,f_RUSSELL=3)
COST={**BP,**FB}
TV=.15/252**.5
def run(k):
    r=P[k].dropna(); r=r['1994':] if k!='TX' else r; ix=r.index; x=r.values
    c=np.cumprod(1+np.clip(x,-.6,2)); vol=pd.Series(x).ewm(span=40,min_periods=30).std().values
    lev=np.minimum(3.,TV/np.maximum(vol,1e-5)); lev=np.where(np.isnan(lev),0,lev)
    cost=COST[k]/1e4
    real=(ix>='2015-06-15'); old=(ix>='1998-01-05')&(ix<'2015-06-15')
    A=(on(ix,s['flat'].astype(float)).fillna(0).values==1)&real; B=(on(ix,s['nofut'].astype(float)).fillna(0).values==1)&real
    C=(on(ix,up.astype(float)).fillna(1).values==0)&old; E=(on(ix,up.astype(float)).fillna(0).values==1)&old; D=(ix>='1998-01-05')
    out=[]; pa=[]; pb=[]; pc=[]
    for nm,fam,md,p in library(c,np.nan_to_num(vol,nan=1.)):
        w=np.zeros(len(x)); w[1:]=(p*lev)[:-1]          # 昨天收盤決定、今天的部位
        res=[]
        for m,store in((A,pa),(B,pb),(C,pc),(D,None)):
            q=np.where(m,w,0.); tn=np.abs(np.diff(q,prepend=0.)); y=q*x-tn*cost
            z=y[m]if store is not pa else y[m]
            # 遮罩結束那天的出場成本記在下一天，補回最後一天
            ex=np.r_[m[1:]==False,False]&m; y2=y.copy(); nxt=np.flatnonzero(ex); y2[nxt]+=y[np.minimum(nxt+1,len(y)-1)]*(~m[np.minimum(nxt+1,len(y)-1)]); z=y2[m]
            sd=z.std(); n=len(z); mu=z.mean() if n else 0
            res+= [mu*25200, mu/sd*252**.5 if n>20 and sd>1e-9 else 0., n, float((q[m]!=0).mean()) if n else 0.]
            if store is not None: store.append(z.astype(np.float32))
        out.append((k,nm,fam,md,*res))
    return out,np.array(pa),np.array(pb),np.array(pc),ix[A],ix[B],ix[C]
if __name__=='__main__':
    from multiprocessing import Pool
    ks=[k for k in COST if k in P]; t0=time.time()
    with Pool(2) as pl: Z=pl.map(run,ks,chunksize=1)
    cols=['標的','策略','族','向']+[f'{a}_{b}' for a in('A','B','C','D') for b in('年%','Sh','n','用')]
    df=pd.DataFrame([r for z in Z for r in z[0]],columns=cols)
    pickle.dump((df,[(k,z[1],z[2],z[3],z[4],z[5],z[6]) for k,z in zip(ks,Z)]),open('scan1.pkl','wb')); print(len(df),'組',round(time.time()-t0),'秒')
