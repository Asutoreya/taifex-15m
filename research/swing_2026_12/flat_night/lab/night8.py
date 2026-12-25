"""30 分版的防呆檢定（完全空手、手上沒部位、週一～四）：鄰近參數、丟硬幣、空手日平移、逐年往前挑、外國指數 2005～2015。"""
from night1 import *
import itertools
FN=np.load('FN.npy'); wk=np.array([(dt.date.fromisoformat(DATES[d])-dt.date.fromisoformat(DATES[max(d-1,0)])).days for d in range(ND)])==1
F=FN&wk; U=M['季線下全部']&wk; V=M['季線上全部']&wk; has=(N0>=0)&wk; rng=np.random.default_rng(11)
def dsh(d,r,m): day=np.zeros(ND); np.add.at(day,d,r); q=day[m&has]; return q.mean()/(q.std()+1e-12)*252**.5
grid=list(itertools.product((15,20,25,30,35,40,45,60,75,90),(.1,.125,.15,.175,.2,.25,.3),(.5,.75,1.),('night','open')))
rows=[]; keep={}
for g in grid:
    d,x,r,R=trade(*g[:3],0.,g[3]); keep[g]=(d,x,r); q=F[d]; u=U[d]; v=V[d]; f=lambda m:x[m].mean() if m.sum()>2 else np.nan
    rows.append((*g,q.sum(),f(q),(x[q]>0).mean(),dsh(d[q],r[q],F),f(u),f(v),*[f(q&(YR[d]>=a)&(YR[d]<=b)) for a,b in((2017,2019),(2020,2022),(2023,2026))]))
G=pd.DataFrame(rows,columns=['分','門檻','停損','出','筆','每筆','勝率','夏普','季線下','季線上','17-19','20-22','23-26'])
print(len(G),'組 完全空手 每筆 5/25/50/75/95',np.percentile(G.每筆,[5,25,50,75,95]).round(3),'夏普',np.percentile(G.夏普,[5,25,50,75,95]).round(2),'都正的比例 %.0f%%'%((G.每筆>0).mean()*100),'三段都正 %.0f%%'%(((G['17-19']>0)&(G['20-22']>0)&(G['23-26']>0)).mean()*100),'季線下每筆中位 %.3f 季線上 %.3f'%(G.季線下.median(),G.季線上.median()))
for c in('分','門檻','停損','出'): print(G.groupby(c)[['筆','每筆','勝率','夏普','季線下','季線上','17-19','20-22','23-26']].median().round(3).to_string())
c=(30,.15,.75,'open'); d,x,r=keep[c]; q=F[d]; obs=x[q].mean(); print('定案',q.sum(),round(obs,3))
e,s,_=sig(30,.15); dd=np.flatnonzero((s!=0)&F&has); i0=e[dd]; dl=at(dd,1,526); ok=(i0>0)&(dl>i0); dd,i0,dl=dd[ok],i0[ok],dl[ok]; res=[]
for sg_ in(1,-1): RR=run(i0,np.full(len(dd),sg_),.75*A[dd],0*A[dd],dl); res.append(ret(RR)/AP[dd])
sim_=np.array([np.where(rng.random(len(dd))<.5,*res).mean() for _ in range(20000)]); print('丟硬幣平均 %.3f p=%.4f'%(sim_.mean(),(sim_>=obs).mean()))
# 整張格子一起丟硬幣：格子中位數贏過真的格子中位數的機率（訊號方向整晚一起翻）
gm=np.median(G.每筆); T=[]
allx=np.full((len(grid),ND),np.nan)
for i,g in enumerate(grid): d,x,_=keep[g]; q=F[d]; allx[i,d[q]]=x[q]
idx=np.flatnonzero(F&has)
B=allx[:,idx]+.00025*0
for _ in range(4000): f_=np.where(rng.random(len(idx))<.5,1.,-1.); T.append(np.median(np.nanmean(B*f_,1)))
T=np.array(T); print('整張格子的中位數 %.3f，隨機翻方向時的 95%% 分位 %.3f，p=%.4f'%(gm,np.percentile(T,95),(T>=gm).mean()))
ix2=np.flatnonzero(has&np.isfinite(A)&(np.arange(ND)>=np.flatnonzero(N0>=0)[0])); f=F[ix2]; d,x,r=keep[c]; xx=np.full(ND,np.nan); xx[d]=x; xx=xx[ix2]
sh_=np.array([np.nanmean(xx[np.roll(f,k)]) for k in range(10,len(ix2)-10)]); print('空手日平移 %d 種 平均 %.3f，比真的好 %.3f'%(len(sh_),sh_.mean(),(sh_>=obs).mean()))
AX=np.full((len(grid),ND),np.nan)
for i,g in enumerate(grid): d,x,_=keep[g]; AX[i,d]=x
AX=AX[:,ix2]; gm2=np.array([np.median(np.nanmean(AX[:,np.roll(f,k)],1)) for k in range(10,len(ix2)-10,2)]); print('整張格子平移 平均 %.3f，比真的好 %.3f'%(gm2.mean(),(gm2>=gm).mean()))
tot=[]
for y in range(2019,2027):
    def sc(g):
        D,X,_=keep[g]; m=U[D]&(YR[D]<y); X=X[m]; return X.mean()/(X.std()+1e-9)*len(X)**.5 if len(X)>20 else -9
    b=max(grid,key=sc); D,X,_=keep[b]; m=F[D]&(YR[D]==y); tot+=list(X[m]); print(y,b,int(m.sum()),round(float(X[m].mean()),3) if m.any() else '-',end='；')
tot=np.array(tot); print('\n往前挑 %d 筆 每筆%+.3f t%.2f 勝率%.0f%%'%(len(tot),tot.mean(),tot.mean()/tot.std()*len(tot)**.5,(tot>0).mean()*100))
G.to_pickle('night8.pkl')
