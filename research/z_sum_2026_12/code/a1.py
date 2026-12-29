"""A 補強：現行規則照跑（真的 z），另外用「總和」加進場／過濾／加大／出場／空手放空／轉空後放空天數／0050。
fam(s, 現行用的 z, zo, 總和用的 z, zo, d1k)：每一類全部組合，順序固定，假訊號可以逐格比。"""
from b1 import *
N_=(2,3,4,5,6,8,10,12,15,20); SR=('期貨','選擇權','合計')
CC=CN
def fam(s,z,zo,zS,oS,which='12345678',src=SR,how='sum',NN=N_):
    K=[];O=[]; e0,x0=s.base(z,zo); m20=pd.Series(s.c).rolling(20).mean().values; put=lambda k,**kw:(K.append(k),O.append(s.run(kw.pop('ent',e0),kw.pop('ext',x0),**kw)))
    SCM={'不限':np.ones(s.n,bool),'月線下':s.c<m20,'季線下':~s.up,'季線上':s.up,'200日線下':np.nan_to_num(s.c/s.ma200)<1}
    for sr in src:
        for N in NN:
            f=zroll(zS,N,how)/N; g=zroll(oS,N,how)/N; S_=f if sr=='期貨' else g if sr=='選擇權' else (f+g)/2; ok=~np.isnan(S_); T=np.nan_to_num(S_,nan=0.); C=conds(s,zS if sr!='選擇權' else oS,N,S_)
            if '1' in which:     # 多一個進場
                for a in AS:
                    for cc in CC:
                        e=ok&(T>=a)&~x0
                        if C[cc] is not None: e=e&C[cc]
                        ent=e0|e
                        for m in(1.,.5): put(('1多進場',sr,N,a,cc,m),ent=ent,sz=s.sz if m==1 else np.where(e0,s.sz,s.sz*m))
            if '2' in which:     # 進場要配合
                for c in(-1.,-.5,-.25,0.,.25,.5,.75,1.,1.25,1.5):
                    for op in('≥','≤'):
                        bad=ok&((T<c) if op=='≥' else (T>c))
                        for cc in('無','季線上','季線下','200日線上','VIX<20'):
                            b=bad if C[cc] is None else bad&C[cc]
                            for m in(0.,.5): put(('2過濾',sr,N,op+str(c),cc,m),sz=np.where(b,s.sz*m,s.sz))
            if '3' in which:     # 進場／抱著時加大
                for a in AS:
                    hi=ok&(T>=a)
                    for m in(1.25,1.5):
                        put(('3進場加大',sr,N,a,m),sz=np.where(hi,s.sz*m,s.sz)); put(('3途中加大',sr,N,a,m),bst=hi,bmul=m)
                        put(('3低的加大',sr,N,-a,m),sz=np.where(ok&(T<=-a),s.sz*m,s.sz))
            if '4' in which:     # 出場
                for b in(0.,.3,.5,.75,1.,1.25,1.5,1.75):
                    lo=ok&(T<=-b)
                    for cc in CC:
                        w=np.ones(s.n,bool) if C[cc] is None else C[cc]
                        put(('4多出場',sr,N,b,cc),ext=x0|(lo&w),ent=e0&~(lo&w)); put(('4要配合才出',sr,N,b,cc),ext=x0&(lo|~w))
                for b in(1.,1.25,1.5,1.75,2.,2.5): put(('4太高就出',sr,N,b,'無'),ext=x0|(ok&(T>=b)),ent=e0&~(ok&(T>=b)))
            if '5' in which:     # 空手放空
                for b in(.3,.5,.75,1.,1.25,1.5,1.75,2.):
                    lo=ok&(T<=-b)
                    for sc in SCM:
                        se=lo&SCM[sc]&~e0
                        for h,kw in dict(d2=dict(shold=2),d5=dict(shold=5),d10=dict(shold=10),d20=dict(shold=20),移動=dict(shold=40,strl=3.),轉正=dict(shold=0,strl=3.)).items():
                            for k0 in(2.,3.): put(('5空手放空',sr,N,b,sc,h,k0),sent=se,sext=(T>=0) if h=='轉正' else None,sk0=k0,smk=2/k0,**kw)
            if '6' in which:     # 轉空後放空幾天
                for b in(-1.,-.5,0.,.3,.5,.75,1.,1.25,1.5):
                    for op in('≤−','>−'):
                        w=ok&((T<=-b) if op=='≤−' else (T>-b))
                        for d in(0,1,3,5,10): put(('6放空天數',sr,N,op+str(b),d),pdays=np.where(w,d,2).astype(np.int64))
            if '7' in which:     # 0050
                for b in AS+(0.,):
                    put(('7不抱0050',sr,N,b),em=np.where(ok&(T<=-b),0.,1.))
                    hi=np.r_[False,(ok&(T>=b))[:-1]]; put(('7季線下也抱',sr,N,b),ew=np.where(hi&(s.ewr>=0),s.ewr,s.ew))
    return K,np.array(O)
def data(seg):
    s=Seg(seg); z,zo=(s.arr(ZT),s.arr(ZO)) if seg=='new' else (s.arr(zold(P0)),np.full(s.n,np.nan)); return s,z,zo
def job(a):
    seg,w,sr,N=a; s,z,zo=data(seg); return fam(s,z,zo,z,zo,w,(sr,),NN=(N,))
if __name__=='__main__':
    import pickle,time; t=time.time(); J=[(seg,w,sr,N) for seg in('new','old') for w in '1234567' for sr in(SR if seg=='new' else('期貨',)) for N in N_]
    with Pool(4) as P: R_=dict(zip(J,P.map(job,J,chunksize=4)))
    pickle.dump(R_,open('/tmp/w/a1.pkl','wb')); print(sum(len(r[0]) for r in R_.values()),'種',round(time.time()-t),'秒')
    s,z,zo=data('new'); so,zp,nn=data('old'); B=bline(s,z,zo); Bo=bline(so,zp,nn); old={k:o for j,(K,O) in R_.items() if j[0]=='old' for k,o in zip(K,O)}
    print('現行',B.round(3),'舊',Bo.round(3)); keep=[]
    for w in '1234567':
        K=sum((R_[('new',w,sr,N)][0] for sr in SR for N in N_),[]); O=np.concatenate([R_[('new',w,sr,N)][1] for sr in SR for N in N_])
        for nm in dict.fromkeys(k[0] for k in K):
            I=[i for i,k in enumerate(K) if k[0]==nm]; o=O[I]; k_=[K[i] for i in I]; Q=np.array([old.get((k[0],'期貨')+k[2:],np.full(8,np.nan)) if k[1]!='選擇權' else np.full(8,np.nan) for k in k_])
            d=o-B; dq=Q-Bo; c1=(d[:,1]>=.03)&(d[:,0]>=0); c2=c1&(d[:,4]>=0)&(d[:,6]>=0); c3=c2&~(dq[:,1]<0)
            print(f'## {nm} {len(I)} 種：夏普變好 {np.mean(d[:,1]>1e-9):.0%}，中位夏普差 {np.median(d[:,1]):+.3f}｜夏普+0.03且年化不差 {c1.sum()}｜再加兩段都不差 {c2.sum()}｜再加舊段不差 {c3.sum()}')
            for i in sorted(np.flatnonzero(c1),key=lambda i:-d[i,1])[:4]: print('    ',k_[i][1:],o[i].round(2),'舊差',dq[i,:2].round(2))
            keep+=[(k_[i],tuple(o[i]),tuple(Q[i])) for i in np.flatnonzero(c3)]
    pickle.dump(keep,open('/tmp/w/a1keep.pkl','wb')); print('過初選',len(keep))
