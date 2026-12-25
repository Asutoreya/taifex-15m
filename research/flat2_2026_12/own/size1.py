"""空手短單（gap10＋night）停損一次賠幾 % 最合適：放進整個規則帳戶，真實回測＋區塊重抽 5 年（主規則優勢打 6 折、短單優勢打 5 折或歸零）。"""
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/w')
from sz0 import *
from numba import njit,prange
sd=st.set_index('date'); D_=[d for d in sd.index if d in DIX]; I=np.array([DIX[d] for d in D_]); rule=sd.rule.reindex(D_).values; rs=sd.rule_small.reindex(D_).values
def ov(sl,hair=0.,which='gn'):
    y=np.zeros(ND)
    if 'g' in which: r,s,x,_=gap10(mask=NOPOS,sl=sl); y[r]+=(x-hair*x.mean())/sl
    if 'n' in which: r,s,x,_=night(mask=NF,sl=sl); y[r]+=(x-hair*x.mean())/sl
    return y[I]
def stt(r): v=np.cumprod(1+r); n=len(r)/245; return (v[-1]**(1/n)-1)*100, r.mean()/r.std()*245**.5, (v/np.maximum.accumulate(np.r_[1,v])[1:]-1).min()*100
new=np.array([d>='2018-08-09' for d in D_])
for nm,base in (('標準倍數',rule),('1.5 倍（<100萬）',rs)):
    print('==',nm)
    for sl in (.75,.5):
        for h in (0,.5,1.):
            print(' 停損%.2f 優勢剩%3.0f%%'%(sl,100-h*100),' '.join('賠%d%%: %5.1f%%/%4.2f/%5.1f%%｜'%((k*100,)+stt((base+k*ov(sl,h))[new])) for k in (0,.01,.02,.03,.04,.05,.06,.08)))
@njit(parallel=True,cache=True)
def boot(A,B,k,n,T,L,seed):
    N=len(A); out=np.empty((n,3))
    for p in prange(n):
        np.random.seed(seed+p); i=np.random.randint(N); v=1.;pk=1.;dd=0.
        for t in range(T):
            if np.random.random()<1/L: i=np.random.randint(N)
            else: i=(i+1)%N
            v*=1+A[i]+k*B[i]; pk=max(pk,v); dd=min(dd,v/pk-1)
        out[p,0]=v; out[p,1]=dd
    return out
print('5 年重抽（全期 2015/6～2026/12 的日子；主規則優勢打 6 折）')
for nm,base in (('標準倍數',rule),('1.5 倍',rs)):
    act=np.abs(base)>0; b=base-.4*base[act].mean()*act
    for sl,h in ((.5,.5),(.5,1.),(.75,.5),(.75,1.)):
        o=ov(sl,h); s=[]
        for k in (0,.01,.02,.03,.04,.05,.06,.08): q=boot(b,o,k,6000,1225,25,7); s.append('賠%d%%: 中位年化%5.1f%% 掉35%%:%4.1f%% 掉25%%:%4.1f%% 最差5%%年化%5.1f%%'%(k*100,(np.median(q[:,0])**.2-1)*100,(q[:,1]<=-.35).mean()*100,(q[:,1]<=-.25).mean()*100,(np.percentile(q[:,0],5)**.2-1)*100))
        print(nm,'停損',sl,'短單優勢剩%d%%'%(100-h*100)); print('   '+'\n   '.join(s))
