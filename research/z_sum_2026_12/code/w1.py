"""逐年往前走：每年只用以前的資料挑參數，拿去做那一年。單日 z 的池子和總和的池子用同一種挑法比。"""
from a1 import *
import time,pickle
@nb.njit(cache=True)
def yagg(r,y,ny,o):
    for i in range(len(r)):
        k=y[i]
        if k>=0: o[k,0]+=r[i]; o[k,1]+=r[i]*r[i]; o[k,2]+=np.log1p(max(r[i],-.99)); o[k,3]+=1
class YSeg(Seg):
    """run() 改成回傳每年的 (和, 平方和, 對數和, 天數)。"""
    def __init__(s,seg):
        super().__init__(seg); y=np.array([int(d[:4]) for d in s.D]); s.y0=y[s.i0]; s.ny=y[-1]-s.y0+1; s.yi=np.where(np.arange(s.n)>=s.i0,y-s.y0,-1)
    def run(s,ent,ext,sz=None,sent=None,sext=None,bst=None,pdays=None,em=None,d1k=None,ew=None,**kw):
        p=dict(P_DEF); p.update(kw); ret=np.zeros(s.n); tr=np.zeros((1,8))
        sim(s.o,s.h,s.l,s.c,s.a,s.ew if ew is None else ew,s.er,s.eon,s.d1k if d1k is None else d1k,s.i0,ent,s.sz if sz is None else sz,ext,s.no if sent is None else sent,s.no if sext is None else sext,s.no if bst is None else bst,s.d2 if pdays is None else pdays,s.one if em is None else em,np.array([float(p[k]) for k in PK]),ret,tr,False)
        o=np.zeros((s.ny,4)); yagg(ret,s.yi,s.ny,o); return o
_Y={}
def ys(seg):
    if seg not in _Y: s=YSeg(seg); _Y[seg]=(s,)+((s.arr(ZT),s.arr(ZO)) if seg=='new' else (s.arr(zold(P0)),np.full(s.n,np.nan)))
    return _Y[seg]
CNW=('無','今天z>0','今天z≥1','總和變大','季線上','200日線上')
def job(a):
    kind,seg,x,N=a; s,z,zo=ys(seg)
    if kind=='B': K,O=grid(s,z,zo,src=(x,),NS=(N,),cn=CNW,stp=STP[:1])
    else: K,O=fam(s,z,zo,z,zo,x[0],(x[1],),NN=(N,))
    return K,O.astype(np.float32)
def shp(A):     # A：(...,4) 加總後
    m=A[...,0]/A[...,3]; v=A[...,1]/A[...,3]-m*m; return m/np.sqrt(np.maximum(v,1e-12))*252**.5
ann=lambda A:(np.exp(A[...,2]/A[...,3]*252)-1)*100
def wf(O,first,how='sh',top=1):
    """O：(種,年,4)。first＝第一個要做的年。回傳每年選到的那一年成績（加總）。"""
    ny=O.shape[1]; R=[];pk=[]
    for y in range(first,ny):
        P=O[:,:y].sum(1); sc=shp(P) if how=='sh' else ann(P); i=np.argsort(-sc)[:top]; R.append(O[i,y].mean(0)); pk.append(i[0])
    return np.array(R),pk
if __name__=='__main__':
    t=time.time()
    for seg in('new','old'):
        src=SRC if seg=='new' else('只用期貨',); J=[('B',seg,sr,N) for sr in src for N in(1,)+NS]+[('A',seg,(w,sr),N) for w in '1234567' for sr in(SR if seg=='new' else('期貨',)) for N in N_]
        with Pool(4) as P: R_=dict(zip(J,P.map(job,J,chunksize=4)))
        s,z,zo=ys(seg); e,x=s.base(z,zo); B=s.run(e,x)[None]; first=3 if seg=='new' else 5
        pool=lambda f:(sum((R_[j][0] for j in J if f(j)),[]),np.concatenate([R_[j][1] for j in J if f(j)]))
        def show(nm,o):
            r=o.sum(0); print(f'  {nm:34s} 年化 {ann(r):6.1f}% 夏普 {shp(r):.2f}｜每年 '+' '.join(f'{ann(v):.0f}' for v in o))
        print('##',seg,'往前走的年份',s.y0+first,'～',s.y0+s.ny-1,round(time.time()-t),'秒'); show('現行規則（同期間）',B[0,first:])
        for nm,f in(('單日 z 的池子（換門檻、條件）',lambda j:j[0]=='B' and j[3]==1),('總和置換的池子',lambda j:j[0]=='B' and j[3]>1),('補強的池子',lambda j:j[0]=='A')):
            K,O=pool(f); O=O.astype(float)
            for how in('sh','ann'):
                for top in(1,30):
                    r,pk=wf(O,first,how,top); show(f'{nm}{len(K)}種 挑{"夏普" if how=="sh" else "年化"}前{top}',r)
                    if top==1: print('        每年選到',[ (K[i][0],)+tuple(K[i][1:6]) for i in pk])
        pickle.dump({k:R_[k] for k in R_},open(f'/tmp/w/w1_{seg}.pkl','wb'))
