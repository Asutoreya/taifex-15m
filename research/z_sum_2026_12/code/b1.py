"""B 置換：總和取代單日 z 的進出場。把一批組合（同一套陣列）全部跑完，回傳每種的成績。
組合＝來源 4 × N 10 × 進場 8 × 出場 9 × 條件 × 觸發 2 × 停損 3。"""
from zs import *
NS=(2,3,4,5,6,8,10,12,15,20); AS=(.3,.5,.75,1.,1.25,1.5,1.75,2.); BS=(0.,.3,.5,.75,1.,1.25,1.5,1.75,None)   # None＝維持單日 z≤−1.5
SRC=('都換','只換期貨','只用期貨','合計'); STP=((2.,3.),(3.,4.),(1.5,2.5)); TRG=(0,1)
def conds(s,z,N,S_):
    c=s.c; r5=np.r_[np.full(5,np.nan),c[5:]/c[:-5]-1]; m20=pd.Series(c).rolling(20).mean().values; ap=s.a/c; mn=pd.Series(z).rolling(N).min().values
    return {'無':None,'今天z>0':z>0,'今天z≥1':z>=1,'總和變大':S_>np.r_[np.nan,S_[:-1]],'每天都>0':mn>0,'月線上':c>m20,'季線上':s.up,'季線下':~s.up,'200日線上':np.nan_to_num(c/s.ma200)>1,'VIX<20':np.nan_to_num(s.vix,nan=15)<20,'ATR<1.2%':ap<.012,'ATR≥1.2%':ap>=.012,'5天漲':r5>0,'5天跌':r5<0}
CN=('無','今天z>0','今天z≥1','總和變大','每天都>0','月線上','季線上','季線下','200日線上','VIX<20','ATR<1.2%','ATR≥1.2%','5天漲','5天跌')
def grid(s,z,zo,d1k=None,how='sum',src=SRC,trg=TRG,stp=STP,cn=CN,raw=False,NS=NS,sent=False):
    """回傳 (keys, 成績 array)。raw＝拿掉濾網、補倉、補口數。"""
    K=[];O=[]; kw=dict(topup=0.,add=0.) if raw else {}; sz=s.szraw if raw else s.sz; none=np.full(s.n,np.nan); zz=z<=-1.5
    for sr in src:
        for N in NS:
            Sf=zroll(z,N,how)/N; So=zroll(zo,N,how)/N
            if sr=='合計': Sf=(Sf+So)/2
            C=conds(s,z,N,Sf)
            Sf_,So_=np.nan_to_num(Sf,nan=0.),np.nan_to_num(So if sr=='都換' else (zo if sr=='只換期貨' else none),nan=-9.); bad=np.isnan(Sf)
            for b in BS:
                ext=zz if b is None else (Sf_<=-b)&~bad if b>0 else (Sf_<=0)&~bad
                for a in AS:
                    e0=Sf_>=a
                    if sr in('都換','只換期貨') : e0=e0|((So_>=(a if sr=='都換' else 1.5))&s.up)
                    for t in trg:
                        e1=e0 if not t else e0&~np.r_[False,e0[:-1]]
                        for cc in cn:
                            e=e1 if C[cc] is None else e1&C[cc]
                            for st_ in stp:
                                O.append(s.run(e,ext,sz=sz,d1k=d1k,k0=st_[0],tr=st_[1],**kw)); K.append((sr,N,a,b,t,cc,st_))
    return K,np.array(O)
def bline(s,z,zo,raw=False,d1k=None):
    kw=dict(topup=0.,add=0.) if raw else {}; e,x=s.base(z,zo); return s.run(e,x,sz=s.szraw if raw else s.sz,d1k=d1k,**kw)
def job(a):
    seg,sr,raw,N=a; s=Seg(seg); z,zo=(s.arr(ZT),s.arr(ZO)) if seg=='new' else (s.arr(zold(P0)),np.full(s.n,np.nan)); return grid(s,z,zo,src=(sr,),raw=raw,NS=(N,))
if __name__=='__main__':
    import pickle,time; t=time.time(); J=[(seg,sr,raw,N) for seg in('new','old') for sr in(SRC if seg=='new' else('只用期貨',)) for raw in(False,True) for N in NS]
    with Pool(4) as P: R_=P.map(job,J,chunksize=1)
    pickle.dump({j:r for j,r in zip(J,R_)},open('/tmp/w/b1.pkl','wb')); print(sum(len(r[0]) for r in R_),'種',time.time()-t,'秒')
