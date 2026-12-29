"""只在進場時看：訊號日期貨 z N 天總和 ≥ th → 進場就 ×1.5（總槓桿上限不變）。和途中加大比。0050 照開盤換手、含成本。"""
from a1 import *
G_={k:Seg(k) for k in('new','old')}
def zs_(s,p):
    l,w,_,_=p
    if s.name=='new': return [s.arr(q) for q in zz(p)]+[s.arr(zz((l,w,1.5,-1.5))[0])]
    return [s.arr(zold(p)),np.full(s.n,np.nan),s.arr(zold((l,w,1.5,-1.5)))]
def hi(f,N,th): return np.nan_to_num(zroll(f,N),nan=-99.)>=th
def sh(x,k): I=np.flatnonzero(~np.isnan(x)); o=x.copy(); o[I]=np.roll(x[I],k); return o
CELL=[(1,2),(1,2.5),(1,3),(3,4.5),(3,6),(5,2.5),(5,5),(5,6),(5,7.5),(8,6),(8,8),(10,7.5),(15,7.5),(20,6)]
def one(a):
    seg,p,k=a; s=G_[seg]; z,zo,f=zs_(s,p); e0,x0=s.base(z,zo); b=s.run(e0,x0,etf=2.); f=sh(f,k) if k else f
    return [np.r_[s.run(e0,x0,sz=np.where(hi(f,N,th),s.sz*1.5,s.sz),etf=2.)-b,s.run(e0,x0,bst=hi(f,N,th),etf=2.)-b] for N,th in CELL]
if __name__=='__main__':
    s=G_['new']; z,zo,f=zs_(s,P0); m=int((~np.isnan(z)).sum())
    with Pool(4) as P: A=np.array(P.map(one,[('new',p,0) for p in NB])); O=np.array(P.map(one,[('old',p,0) for p in NB])); F=np.array(P.map(one,[('new',P0,int(k)) for k in np.linspace(60,m-60,200)]))
    ip=NB.index(P0); e0,x0=s.base(z,zo); B,rb,tb=s.run(e0,x0,full=True,etf=2.); L=[x for x in tb if x[0]==1]; print('現行',B.round(2),'多單',len(L),'筆')
    for i,(N,th) in enumerate(CELL):
        h=hi(f,N,th); w=[x for x in L if h[int(x[1])-1]]; g=[(s.D[int(x[1])],round(float((x[4]/x[3]-1)*100),1),float(s.sz[int(x[1])-1])) for x in w]
        for nm,o in(('進場',0),('途中',8)): print(f'N={N}≥{th} {nm}: 年化{A[ip,i,o]:+.1f} 夏普{A[ip,i,o+1]:+.3f} 回檔{A[ip,i,o+2]:+.1f} 前{A[ip,i,o+4]:+.3f} 後{A[ip,i,o+6]:+.3f} 81組變好{np.mean(A[:,i,o+1]>0):.0%} 舊{O[ip,i,o]:+.2f}/{O[ip,i,o+1]:+.3f}({np.mean(O[:,i,o+1]>0):.0%}) 假追上{np.mean(F[:,i,o+1]>=A[ip,i,o+1]):.0%} 假平均年化{F[:,i,o].mean():+.1f}',f'｜進場符合 {len(w)} 筆 {g}' if o==0 and len(w)<=16 else f'｜進場符合 {len(w)} 筆' if o==0 else '')
    v=np.array([zroll(f,5)[int(x[1])-1] for x in L]); y=np.array([(x[4]/x[3]-1)*100 for x in L])
    print('進場前一天的 5 天總和 分布',np.nanpercentile(v,[0,10,25,50,75,90,100]).round(1)); 
    for a,b in((-99,0),(0,2.5),(2.5,5),(5,7.5),(7.5,99)): q=(v>=a)&(v<b); print(f'  {a}~{b}: {q.sum()} 筆 平均 {y[q].mean() if q.any() else 0:+.2f}% 勝率 {np.mean(y[q]>0) if q.any() else 0:.0%}')
