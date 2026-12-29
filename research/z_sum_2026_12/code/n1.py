"""報告用的數字：置換贏現行的種數、②的細節。"""
from b1r import *
R_=pickle.load(open('/tmp/w/b1.pkl','rb')); s=Seg('new'); z,zo=s.arr(ZT),s.arr(ZO)
for raw in(False,True):
    B=bline(s,z,zo,raw); O=np.concatenate([o for j,(K,o) in R_.items() if j[0]=='new' and j[2]==raw]); K=sum((K for j,(K,o) in R_.items() if j[0]=='new' and j[2]==raw),[])
    x=np.array([k[3] is None for k in K]); w=(O[:,0]>B[0])&(O[:,1]>B[1]); print('只留訊號' if raw else '完整規則',len(O),'種；兩項都贏',w.sum(),'；只贏年化',(O[:,0]>B[0]).sum(),'只贏夏普',(O[:,1]>B[1]).sum(),'；出場也用總和的',(~x).sum(),'種裡夏普最高',O[~x,1].max().round(2),'年化最高',O[~x,0].max().round(1),'中位',np.median(O[~x,:3],0).round(2),'；出場單日z 中位',np.median(O[x,:3],0).round(2))
    for i in np.flatnonzero(w)[:12]: print('   ',K[i],O[i].round(2))
e0,x0=s.base(z,zo); B,rb,tb=s.run(e0,x0,etf=2.,full=True); T=zroll(z,6)+zroll(zo,6); bl=np.nan_to_num(T,nan=99.)<=-6
busy=np.zeros(s.n,bool)
for t in tb: busy[int(t[1]):int(min(t[2]+(t[7]==0),s.n))]=True
hd=(~busy)&(s.ew>0); hd[:s.i0]=False; oo=np.full(s.n,np.nan); oo[:-1]=((1+s.er[:-1])/(1+s.eon[:-1])*(1+s.eon[1:])-1)*100
J=np.flatnonzero(hd&np.r_[False,bl[:-1]]); K=np.flatnonzero(hd&~np.r_[False,bl[:-1]]); x,y=oo[J],oo[K]; x,y=x[x==x],y[y==y]
print('②空手、季線上：擋掉',len(J),'天，開盤到隔天開盤平均',x.mean().round(3),'其他',len(K),y.mean().round(3),'t',((x.mean()-y.mean())/np.sqrt(x.var()/len(x)+y.var()/len(y))).round(2),'年份占比',{Y:(int(sum(s.D[j][:4]==Y for j in J)),round(float(np.nansum([oo[j] for j in J if s.D[j][:4]==Y])),1)) for Y in sorted({d[:4] for d in s.D[s.i0:]})})
g=np.split(J,np.flatnonzero(np.diff(J)>5)+1); g=sorted(g,key=lambda a:np.nansum(oo[a])); print('段數',len(g),[(s.D[a[0]],len(a),round(float(np.nansum(oo[a])),1)) for a in g[:3]])
for m in(1,2,3):
    b2=bl.copy()
    for a in g[:m]: b2[a[0]-1:a[-1]]=False
    r=s.run(e0,x0,etf=2.,em=np.where(b2,0.,1.)); print('拿掉最有利',m,'段',(r-B)[:2].round(3))
q=s.run(e0,x0,etf=2.,em=np.where(bl,0.,1.),full=True)[1]; Y=np.array([d[:4] for d in s.D[s.i0:]]); print('每年差',{y:round(float((np.prod(1+q[Y==y])-np.prod(1+rb[Y==y]))*100),1) for y in sorted(set(Y))})
print('現在：',[(s.D[i],z[i],zo[i],round(zroll(z,3)[i],2),round(zroll(z,5)[i],2),round(T[i],2)) for i in range(s.n-3,s.n)])
