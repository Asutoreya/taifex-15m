"""參數分散：同一套規則用 z 看 3～7 天、門檻 1.25～1.75 各做一份，平均後和單一參數比。理想部位、含成本。"""
import os,sys; sys.path.insert(0,'/home/claude/work/repo/research/swing_2026_12/health')
from common import *
import itertools,pickle
from multiprocessing import Pool
E1='2026-12-24'
def one(a):
    seg,l,w,p,q=a; f=lambda z:{d:(v*1.5/p if v>0 else v*1.5/q) for d,v in z.items()}
    src=OLD; z=f(zc(src,l,w)); o=f(zc(ORR,l,w)) if seg=='new' else {}
    st0,e=(S0,E1) if seg=='new' else (O0,O1); R_,tx,_=rules(start=st0,end=e,ZT=z,ZO=o,D1=DAY1 if seg=='new' else DAYL); A_=account(R_,tx,cap=4e9,mult=10.,start=st0)
    v=np.array([x[1] for x in A_]); inL=np.zeros(len(A_)); return a,daily(A_),len(R_['txL'][1])
if __name__=='__main__':
    L=[(s_,l,w,p,q) for s_ in('old','new') for l in(3,4,5,6,7,8) for w in(40,60,90) for p in(1.25,1.5,1.75) for q in(1.25,1.5,1.75)]
    with Pool(2) as P: R=P.map(one,L,chunksize=9)
    pickle.dump({a:(r,n) for a,r,n in R},open('/home/claude/work/lab/ens.pkl','wb')); print(len(R))
