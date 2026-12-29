"""補強②的壞處：訊號如果沒用（整段錯開日期）每年少賺多少；每一段被擋掉的 0050 漲跌；每年差。0050 照開盤換手、含成本。"""
from a1 import *
s,z,zo=data('new'); e0,x0=s.base(z,zo); B,rb,tb=s.run(e0,x0,full=True,etf=2.)
def em(f,g): return np.where(np.nan_to_num(zroll(f,6)+zroll(g,6),nan=99.)<=-6,0.,1.)
def sh(x,k): I=np.flatnonzero(~np.isnan(x)); o=x.copy(); o[I]=np.roll(x[I],k); return o
E=em(z,zo); r,q,t=s.run(e0,x0,em=E,full=True,etf=2.); print('現行',B.round(2),'②',r.round(2))
m=int((~np.isnan(z)).sum()); D=np.array([s.run(e0,x0,em=em(sh(z,int(k)),sh(zo,int(k))),etf=2.)-B for k in np.linspace(60,m-60,300)])
print('假訊號 300 份 年化差：平均 %.2f 中位 %.2f 5%% %.2f 95%% %.2f；夏普差 平均 %.3f 5%% %.3f；回檔差 平均 %.2f 最差 %.2f；變差比例 %.0f%%'%(D[:,0].mean(),np.median(D[:,0]),*np.percentile(D[:,0],[5,95]),D[:,1].mean(),np.percentile(D[:,1],5),D[:,2].mean(),D[:,2].min(),100*np.mean(D[:,0]<0)))
d=np.log1p(q)-np.log1p(rb); Y=np.array([x[:4] for x in s.D[s.i0:]]); print('每年差',{y:round(100*(np.prod(1+q[Y==y])-np.prod(1+rb[Y==y])),1) for y in sorted(set(Y))})
# 段：帳戶有差的日子
J=np.flatnonzero(np.abs(d)>1e-6); g=np.split(J,np.flatnonzero(np.diff(J)>5)+1); G=sorted([(round(100*(np.exp(d[a[0]:a[-1]+1].sum())-1),1),s.D[s.i0+a[0]],s.D[s.i0+a[-1]],len(a)) for a in g if len(a)])
print('段數',len(G),'有利',sum(x[0]>0 for x in G),'不利',sum(x[0]<0 for x in G)); print('最不利',G[:6]); print('最有利',G[-6:])
cum=np.cumsum(d); print('落後現行最久/最深：最深 %.1f%%'%(100*(np.exp((cum-np.maximum.accumulate(cum)).min())-1))); pk=np.maximum.accumulate(cum); below=cum<pk-1e-6; best=c=0
for i,b in enumerate(below):
    c=c+1 if b else 0
    if c>best: best,ei=c,i
print('最長沒有新好處',best,'天',s.D[s.i0+ei-best+1],s.D[s.i0+ei])
x=cum-np.maximum.accumulate(cum); i=int(np.argmin(x)); k=int(np.argmax(cum[:i+1])); print('最深落後',s.D[s.i0+k],'→',s.D[s.i0+i],round(100*(np.exp(x[i])-1),1))
