"""B2 置換（多空都看總和）：S≥A 做多、S≤−B 做空（取代轉空後放空 1～2 天）。"""
from b1 import *
HO=dict(d2=dict(shold=2),d5=dict(shold=5),d10=dict(shold=10),d20=dict(shold=20),轉正=dict(shold=0,strl=3.),到做多=dict(shold=0,strl=3.))
SC=('不限','月線下','季線下','季線上'); LX=('總和≤−B','單日z≤−1.5','總和≤0'); BSS=(.3,.5,.75,1.,1.25,1.5,1.75,2.)
def grid2(s,z,zo,NS=NS,src=('都換','只用期貨'),d1k=None):
    K=[];O=[]; m20=pd.Series(s.c).rolling(20).mean().values; SCM={'不限':None,'月線下':s.c<m20,'季線下':~s.up,'季線上':s.up}
    for sr in src:
        for N in NS:
            Sf=np.nan_to_num(zroll(z,N)/N,nan=0.); So=np.nan_to_num(zroll(zo,N)/N,nan=-9.)
            for a in AS:
                e=Sf>=a
                if sr=='都換': e=e|((So>=a)&s.up)
                for b in BSS:
                    sh_=Sf<=-b
                    for lx in LX:
                        x=sh_ if lx==LX[0] else np.nan_to_num(z)<=-1.5 if lx==LX[1] else Sf<=0
                        for sc in SC:
                            se=sh_ if SCM[sc] is None else sh_&SCM[sc]
                            for ho,kw in HO.items(): O.append(s.run(e&~se,x|se,sent=se,sext=(Sf>=0) if ho=='轉正' else None,poston=0.,d1k=d1k,**kw)); K.append((sr,N,a,b,lx,sc,ho))
    return K,np.array(O)
def job2(a):
    seg,sr,N=a; s=Seg(seg); z,zo=(s.arr(ZT),s.arr(ZO)) if seg=='new' else (s.arr(zold(P0)),np.full(s.n,np.nan)); return grid2(s,z,zo,NS=(N,),src=(sr,))
if __name__=='__main__':
    import time; t=time.time(); J=[(seg,sr,N) for seg in('new','old') for sr in(('都換','只用期貨') if seg=='new' else('只用期貨',)) for N in(1,)+NS]
    with Pool(4) as P: R_=dict(zip(J,P.map(job2,J,chunksize=1)))
    s=Seg('new'); so=Seg('old'); B=bline(s,s.arr(ZT),s.arr(ZO)); Bo=bline(so,so.arr(zold(P0)),np.full(so.n,np.nan)); print(sum(len(r[0]) for r in R_.values()),'種',round(time.time()-t),'秒'); print('現行',B.round(2),'舊段',Bo.round(2))
    old={k[1:]:o for j,(K,O) in R_.items() if j[0]=='old' for k,o in zip(K,O)}
    for sr in('都換','只用期貨'):
        K=sum((R_[('new',sr,N)][0] for N in(1,)+NS),[]); O=np.concatenate([R_[('new',sr,N)][1] for N in(1,)+NS]); Q=np.array([old[k[1:]] for k in K])
        print('---',sr,len(K),'種 夏普＋年化都贏',int(((O[:,1]>B[1])&(O[:,0]>B[0])).sum()),'；中位',np.median(O[:,:3],0).round(2),'；舊段中位',np.median(Q[:,:3],0).round(2))
        for i,nm in((4,'做多出場'),(5,'放空條件'),(6,'放空抱法'),(1,'N')): print('  ',nm,' '.join(f"{v}:{np.median(O[[k[i]==v for k in K],1]):.2f}/舊{np.median(Q[[k[i]==v for k in K],1]):.2f}" for v in dict.fromkeys(k[i] for k in K)))
        for i in np.argsort(-O[:,1])[:6]: print('   最好',K[i][1:],O[i].round(2),'舊',Q[i,:3].round(2))
