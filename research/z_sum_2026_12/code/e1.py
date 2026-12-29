"""多一個出場（也擋進場）：最近 N 天裡 z≤−1.5 的天數減 z≥+1.5 的天數 ≥ K → 出場。另外也看普通總和、越近權重越大。81 組鄰近、舊段、逐筆、假訊號。"""
from a1 import *
G_={k:Seg(k) for k in('new','old')}; CNT=[('cnt',N,K*1.5/N) for N in(5,8,10,12,15,20,25,30) for K in(1,2,3,4,5,6)]; SRX=('期貨','選擇權','合計')
def sg(f,g,sr,how,N): F=zroll(f,N,how)/N; Q=zroll(g,N,how)/N; return F if sr=='期貨' else Q if sr=='選擇權' else (F+Q)/2
def one(a):
    seg,p,kk=a; s=G_[seg]; l,w,_,_=p
    if seg=='new': z,zo=(s.arr(q) for q in zz(p)); f,g=(s.arr(q) for q in zz((l,w,1.5,-1.5)))
    else: z,zo=s.arr(zold(p)),np.full(s.n,np.nan); f,g=s.arr(zold((l,w,1.5,-1.5))),np.full(s.n,np.nan)
    if kk: I=np.flatnonzero(~np.isnan(f)); f=f.copy(); f[I]=np.roll(f[I],kk); g=g.copy(); g[I]=np.roll(g[I],kk)
    e0,x0=s.base(z,zo); b0=s.run(e0,x0); o=[]
    for sr in SRX:
        for h,N,b in CNT: X=np.nan_to_num(sg(f,g,sr,h,N),nan=9.)<=-b+1e-9; o.append(s.run(e0&~X,x0|X)-b0)
    return np.array(o)
if __name__=='__main__':
    m=2100
    with Pool(4) as P: A=np.array(P.map(one,[('new',p,0) for p in NB])); O=np.array(P.map(one,[('old',p,0) for p in NB])); F=np.array(P.map(one,[('new',P0,int(k)) for k in np.linspace(60,m-60,150)]))
    ip=NB.index(P0); KK=[(sr,)+c for sr in SRX for c in CNT]; print('假訊號位移資料長',int((~np.isnan(G_['new'].arr(ZT))).sum()))
    for sr in SRX:
        print('##',sr,'夏普差/年化差/回檔差（前/後段夏普差）81組變好｜這格假訊號追上｜舊段主參數 夏普差、81組變好')
        for N in(5,8,10,12,15,20,25,30):
            print(f' N={N:2d}',' | '.join(f'≥{K}天: {A[ip,i,1]:+.2f}/{A[ip,i,0]:+.1f}/{A[ip,i,2]:+.1f}({A[ip,i,4]:+.2f}/{A[ip,i,6]:+.2f}) {np.mean(A[:,i,1]>0):.0%} 假{np.mean(F[:,i,1]>=A[ip,i,1]):.0%}'+(f' 舊{O[ip,i,1]:+.2f} {np.mean(O[:,i,1]>0):.0%}' if sr=='期貨' else '') for K in range(1,7) for i in [KK.index((sr,'cnt',N,K*1.5/N))]))
    sc=lambda D:np.where((D[...,0]>=0)&(D[...,4]>=0)&(D[...,6]>=0),D[...,1],-9.); b=sc(A[ip]); f=sc(F); print('整類最好',b.max().round(3),KK[int(np.argmax(b))],'假中位',np.median(f.max(1)).round(3),'追上',np.mean(f.max(1)>=b.max()),'｜過關種數',(b>=.03).sum(),np.median((f>=.03).sum(1)),np.mean((f>=.03).sum(1)>=(b>=.03).sum()))
    # 逐筆：期貨 20 天 ≥4 天
    s=G_['new']; z,zo=s.arr(ZT),s.arr(ZO); e0,x0=s.base(z,zo); B,rb,tb=s.run(e0,x0,full=True)
    for sr,N,K in(('期貨',20,4),('期貨',15,4),('選擇權',5,1)):
        X=np.nan_to_num(sg(z,zo,sr,'cnt',N),nan=9.)<=-K*1.5/N+1e-9; r,q,t=s.run(e0&~X,x0|X,full=True); La={int(x[1]):x for x in tb if x[0]==1}; Lb={int(x[1]):x for x in t if x[0]==1}
        dif=[(s.D[k],'少做' if k not in Lb else '多做' if k not in La else '改出場 '+s.D[int(La[k][2])-(La[k][7]==2)]+'→'+s.D[int(Lb[k][2])-(Lb[k][7]==2)],round((La[k][4]/La[k][3]-1)*100,1) if k in La else None,round((Lb[k][4]/Lb[k][3]-1)*100,1) if k in Lb else None) for k in sorted(set(La)|set(Lb)) if not(k in La and k in Lb and La[k][2]==Lb[k][2])]
        Y=np.array([d[:4] for d in s.D[s.i0:]]); print(sr,N,K,'天｜',r.round(2),'動到',len(dif),'筆',dif); print('   每年差',{y:round(100*(np.prod(1+q[Y==y])-np.prod(1+rb[Y==y])),1) for y in sorted(set(Y))})
        print('   訊號天數',int(X[s.i0:].sum()),'抱單中觸發',sum(1 for x in tb if x[0]==1 and X[int(x[1]):int(x[2])].any()))
