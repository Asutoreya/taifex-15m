"""單一部位的分散：z 用 3 天（4/5/6）平均、中位數（3 票 2 票），對照三份各跑。真實訊號（含成本）＋鄰近門檻＋ 60 個假世界。"""
import os,sys; sys.path.insert(0,'/home/claude/work/repo/research/swing_2026_12/health')
from common import *
import itertools,pickle
from multiprocessing import Pool
E1='2026-12-24'
def comb(src,ls,w,how):
    Z=[zc(src,l,w) for l in ls]; ds=set(Z[0]).intersection(*Z[1:]); f={'mean':np.mean,'med':np.median}[how]; return {d:float(f([z[d] for z in Z])) for d in ds}
def one(a):
    seg,ls,w,how,p=a; f=lambda z:{d:v*1.5/p for d,v in z.items()}
    z=f(comb(OLD,ls,w,how)); o=f(comb(ORR,ls,w,how)) if seg=='new' else {}
    st0,e=(S0,E1) if seg=='new' else (O0,O1); R_,tx,_=rules(start=st0,end=e,ZT=z,ZO=o,D1=DAY1 if seg=='new' else DAYL); A_=account(R_,tx,cap=4e9,mult=10.,start=st0); return a,daily(A_),len(R_['txL'][1])
def SS(r): v=np.cumprod(1+r); return np.array([(v[-1]**(252/len(r))-1)*100,r.mean()/r.std()*252**.5,(v/np.maximum.accumulate(np.r_[1.,v])[1:]-1).min()*100])
if __name__=='__main__':
    L=[(s_,ls,w,h,p) for s_ in('old','new') for ls in((5,),(4,5,6),(3,4,5,6,7)) for w in(40,60,90) for h in(('mean',) if len(ls)==1 else('mean','med')) for p in(1.25,1.35,1.5,1.75)]
    with Pool(2) as P: R=P.map(one,L,chunksize=6)
    D={a:(r,n) for a,r,n in R}; pickle.dump(D,open('/home/claude/work/lab/comp1.pkl','wb'))
    for s_ in('old','new'):
        for ls in((5,),(4,5,6),(3,4,5,6,7)):
            for h in(('mean',) if len(ls)==1 else('mean','med')):
                X=np.array([SS(D[(s_,ls,w,h,p)][0]) for w in(40,60,90) for p in(1.25,1.35,1.5,1.75)]); c=[(p,*SS(D[(s_,ls,60,h,p)][0]).round(2),D[(s_,ls,60,h,p)][1]) for p in(1.25,1.35,1.5)]
                print(s_,ls,h,'12 組中位 年化%.1f 夏普%.2f 回檔%.1f｜最差 夏普%.2f 回檔%.1f'%(*np.median(X,0),X[:,1].min(),X[:,2].min()),'｜60天窗：',c)
