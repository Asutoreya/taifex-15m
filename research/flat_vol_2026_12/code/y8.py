"""口數看波動：界線×高低整片、同平均風險對照、打亂波動標籤、前後段、優勢打折與賠錢年機率、整個帳戶逐年"""
from y7 import *
yr=11.53; R=np.r_[QG[0],QN[0]]; X=np.r_[QG[2],QN[2]]/.75; A=AP[R]; Y=YR[R]; o=np.argsort(np.r_[QG[0],QN[0]-.5],kind='stable')
def met(f,x=X):
    z=x*f; e=np.cumsum(z[o]); dd=(e-np.maximum.accumulate(np.r_[0,e])[1:]).min(); T=np.array([z[Y==k].sum() for k in YY]); return z.sum()/yr*100,dd*100,z.mean()/z.std()*(len(z)/yr)**.5,(T<0).sum(),T.min()*100,T
fs='每年%+.1f 回落%.1f 夏普%.2f 賠%d年 最差%.1f'
print('固定2%',fs%met(np.full(len(X),.02))[:5])
for hi,lo in ((.03,.015),(.025,.015),(.02,.01),(.02,.015),(.03,.01)):
    for th in (1.,1.2,1.3,1.4,1.5,1.6,1.8,2.,2.5):
        f=np.where(A>=th,hi,lo); m=met(f); k=met(np.full(len(X),f.mean())); print('%.1f/%.1f 界%.1f 平均%.2f%%'%(hi*100,lo*100,th,f.mean()*100),fs%m[:5],'｜同平均固定',fs%k[:5])
rng=np.random.default_rng(1); f=np.where(A>=1.5,.03,.015); s0=met(f)
P=np.array([[*(lambda m:(m[2],m[1]))(met(rng.permutation(f)))] for _ in range(4000)]); print('打亂標籤：夏普≥真的 p=%.3f，回落≤真的 p=%.3f；打亂中位夏普 %.2f 回落 %.1f'%((P[:,0]>=s0[2]).mean(),(P[:,1]>=s0[1]).mean(),np.median(P[:,0]),np.median(P[:,1])))
for l,m in (('2015-2020',Y<=2020),('2021-2026',Y>2020)):
    for n,ff in (('固定同平均',np.full(len(X),f[m].mean())),('看波動',f)): z=(X*ff)[m]; print(l,n,'總和%+.1f%% 每筆夏普%.3f'%(z.sum()*100,z.mean()/z.std()))
# 模擬：每年 22.6+8.6 筆，波動照歷史抽；優勢全／半／零
K=20000; n=31
for e in (1.,.5,0.):
    x=X-(1-e)*X.mean(); i=rng.integers(0,len(X),(K,n))
    for l,ff in (('固定2%',np.full(len(X),.02)),('3/1.5',f),('2/1',np.where(A>=1.5,.02,.01))):
        z=(x*ff)[i].sum(1); print('優勢%.1f'%e,l,'一年賠機率%.0f%% 中位%+.1f%% 最差5%% %.1f%%'%((z<0).mean()*100,np.median(z)*100,np.percentile(z,5)*100))
    # 5 年從高點掉 15%（合計停用線）
    i=rng.integers(0,len(X),(8000,n*5))
    for l,ff in (('固定2%',np.full(len(X),.02)),('3/1.5',f)):
        c=np.cumsum((x*ff)[i],1); d=(c-np.maximum.accumulate(np.c_[np.zeros(len(c)),c],1)[:,1:]).min(1); print('   5年內從高點掉15%%：%s %.0f%%'%(l,(d<=-.15).mean()*100))
sd=st.set_index('date'); y=np.array([int(d[:4]) for d in sd.index]); IX=[DIX.get(d) for d in sd.index]
def full(ff):
    v=np.zeros(ND); np.add.at(v,R,X*ff); add=np.array([v[i] if i is not None else 0 for i in IX]); return add
for l,ff in (('只有規則',np.zeros(len(X))),('規則＋兩招 固定2%',np.full(len(X),.02)),('規則＋兩招 看波動',f)):
    t=sd.rule.values+full(ff); v=np.cumprod(1+t); print(l,'年化%.1f%% 回檔%.1f%% 夏普%.2f'%((v[-1]**(252/len(v))-1)*100,(v/np.maximum.accumulate(np.r_[1,v])[1:]-1).min()*100,t.mean()/t.std()*252**.5),' '.join('%d:%+.0f%%'%(k%100,(np.prod(1+t[y==k])-1)*100) for k in YY))
