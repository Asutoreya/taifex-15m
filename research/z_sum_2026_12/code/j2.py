"""補強①（抱多單途中期貨 z 5 天總和 ≥7.5 → 隔天開盤 ×1.5、每筆一次、總槓桿上限不變）的壞處：訊號沒用時、逐筆、每年、落後多深。0050 照開盤換手、含成本。"""
from a1 import *
s,z,zo=data('new'); e0,x0=s.base(z,zo); B,rb,tb=s.run(e0,x0,full=True,etf=2.)
def bs(f): return np.nan_to_num(zroll(f,5),nan=-99.)>=7.5
def sh(x,k): I=np.flatnonzero(~np.isnan(x)); o=x.copy(); o[I]=np.roll(x[I],k); return o
b=bs(z); r,q,t=s.run(e0,x0,bst=b,full=True,etf=2.); print('現行',B.round(3),'①',r.round(3))
m=int((~np.isnan(z)).sum()); R=np.array([s.run(e0,x0,bst=bs(sh(z,int(k))),etf=2.) for k in np.linspace(60,m-60,300)]); D=R-B
print('假訊號 300 份 年化差 平均 %.2f 中位 %.2f 5%% %.2f 95%% %.2f｜夏普差 平均 %.3f 5%% %.3f 95%% %.3f，贏過真的 %.1f%%｜回檔差 平均 %.2f 最差 %.2f｜年化變差 %.0f%% 夏普變差 %.0f%%'%(D[:,0].mean(),np.median(D[:,0]),*np.percentile(D[:,0],[5,95]),D[:,1].mean(),*np.percentile(D[:,1],[5,95]),100*np.mean(D[:,1]>=(r-B)[1]),D[:,2].mean(),D[:,2].min(),100*np.mean(D[:,0]<0),100*np.mean(D[:,1]<0)))
d=np.log1p(q)-np.log1p(rb); Y=np.array([x[:4] for x in s.D[s.i0:]]); print('每年差',{y:round(float(100*(np.prod(1+q[Y==y])-np.prod(1+rb[Y==y]))),1) for y in sorted(set(Y))})
L=[x for x in tb if x[0]==1]; ev=[]
for x in L:
    a,e=int(x[1]),int(min(x[2]+(x[7]==0),s.n)); j=next((j for j in range(a,e) if b[j-1] and (j<x[2] or x[7]==0)),None)
    if j is None: continue
    k=slice(j-s.i0,min(e+25,s.n)-s.i0); k2=slice(j-s.i0,e-s.i0); w=np.cumsum(d[k2]); ev.append((s.D[a],s.D[j],s.D[min(int(x[2]),s.n-1)],round((x[4]/s.o[j]-1)*100,1),round(float(100*(np.exp(d[k2].sum())-1)),1),round(float(100*(np.exp(min(0,w.min()))-1)),1)))
print(len(ev),'筆 進場／加大日／出場／加大後到出場%／帳戶多賺%／中途最多多虧%'); [print('  ',v) for v in ev]
g=[v[4] for v in ev]; print('帳戶多賺：幫忙',sum(x>0.05 for x in g),'倒忙',sum(x<-0.05 for x in g),'最差',min(g),'最好',max(g),'中途最多多虧',min(v[5] for v in ev))
cum=np.cumsum(d); x=cum-np.maximum.accumulate(cum); i=int(np.argmin(x)); k=int(np.argmax(cum[:i+1])); print('最深落後',s.D[s.i0+k],'→',s.D[s.i0+i],round(float(100*(np.exp(x[i])-1)),1))
def worst(v,h): c=np.cumsum(np.log1p(v)); return round(float(100*(np.exp((c[h:]-c[:-h]).min())-1)),1)
print('最差單日/5天/20天 現行',round(float(rb.min()*100),1),worst(rb,5),worst(rb,20),'①',round(float(q.min()*100),1),worst(q,5),worst(q,20))
