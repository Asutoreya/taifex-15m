"""問題 0、1：總和是什麼；總和之後的漲跌（事件、扣平常、錯開日期）；和單日 z 一起看有沒有額外資訊。"""
from zs import *
from scipy import stats
SG={k:Seg(k) for k in('new','old')}; s=SG['new']; so=SG['old']
print('引擎抽查：', [float(np.abs(s.run(*s.base(s.arr(ZT),s.arr(ZO)),full=True,cf=c)[1]-s.run(*s.base(s.arr(ZT),s.arr(ZO)),full=True)[1]).max()) for c in(0,.0002)])
z=s.arr(ZT); zo=s.arr(ZO); zp=so.arr(zold(P0))
print('一、總和和「單日 z、但看更長天數」的相關（新段）')
for N in(2,3,5,8,10,15,20):
    S_=zroll(z,N); best=[]
    for L in range(5,31):
        x=s.arr(zc(OLD,L,60)); m=~np.isnan(S_)&~np.isnan(x); best.append((np.corrcoef(S_[m],x[m])[0,1],L))
    m=~np.isnan(S_)&~np.isnan(z); print(f' N={N:2d} 總和標準差 {np.nanstd(S_):.2f}（平均每天 {np.nanstd(S_)/N:.2f}）｜和今天的 z 相關 {np.corrcoef(S_[m],z[m])[0,1]:.2f}｜最像「{max(best)[1]} 日變化」的 z，相關 {max(best)[0]:.2f}')
H=(1,2,3,5,10,20,40)
def fwd(s):
    F={}
    for k in H:
        f=np.full(s.n,np.nan); f[:s.n-1-k]=(s.o[1+k:]/s.o[1:s.n-k]-1)*100; F[k]=f
    return F
def ev(b,gap=5):
    I=np.flatnonzero(b); o=[]; last=-99
    for i in I:
        if i-last>gap: o.append(i)
        last=i
    return np.array(o,int)
for nm,s_,zz in(('新段 外資期貨',s,z),('新段 外資選擇權',s,zo),('舊段 外資現貨代替',so,zp)):
    F=fwd(s_); m=~np.isnan(zz); m[:s_.i0]=False; v0=s_.i0; span=s_.n-v0
    print('##',nm,'平常',' '.join(f'{k}天{np.nanmean(F[k][m]):+.2f}' for k in H))
    print(' 二、等級相關（訊號 vs 之後 k 天報酬；括號＝扣掉今天 z 之後剩下的偏相關）')
    for N in(1,2,3,5,8,10,15,20):
        S_=zroll(zz,N); o=[]
        for k in H:
            q=m&~np.isnan(S_)&~np.isnan(F[k]); a,b,c=(stats.rankdata(x[q]) for x in(S_,F[k],zz)); r=np.corrcoef(a,b)[0,1]
            if N>1: rc=np.corrcoef([a,b,c]); pr=(rc[0,1]-rc[0,2]*rc[1,2])/((1-rc[0,2]**2)*(1-rc[1,2]**2))**.5; o.append(f'{k}天{r:+.3f}({pr:+.3f})')
            else: o.append(f'{k}天{r:+.3f}')
        print(f'  N={N:2d}',' '.join(o))
    print(' 三、事件（同方向隔超過 5 天的第一天）之後比平常多賺 %（順方向），[] ＝整段錯開日期後有幾成一樣好；門檻＝和「單日 z ±1.5」一樣少見的那個分位')
    qs=(np.nanmean(zz[m]>=1.5),np.nanmean(zz[m]<=-1.5))
    for N in(1,2,3,5,8,10,15,20):
        S_=zroll(zz,N); S_[:v0]=np.nan; ok=~np.isnan(S_)
        for sg,nm2,q in((1,'做多',qs[0]),(-1,'放空',qs[1])):
            th=np.quantile(S_[ok]*sg,1-q); I=ev(np.nan_to_num(S_*sg,nan=-99)>=th); o=[]
            for k in H:
                y=F[k]; r=(np.nanmean(y[I])-np.nanmean(y[ok]))*sg; fk=np.array([(np.nanmean(y[v0+(I-v0+u)%span])-np.nanmean(y[ok]))*sg for u in range(60,span-60,4)]); o.append(f'{k}天{r:+.2f}[{np.mean(fk>=r)*100:.0f}%]')
            print(f'  N={N:2d} {nm2} 總和{">=" if sg>0 else "<=-"}{th:.1f}（平均每天 {th/N:.2f}）{len(I):3d}次',' '.join(o))
