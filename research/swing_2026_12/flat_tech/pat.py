"""交易日誌的型態（analyze.py 原封不動）放進 2011～2026 的 15 分K、60 分K：每一根都判斷，只留「剛成立」的那根。"""
import sys, os; sys.path.insert(0,os.environ.get('REPO',os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','..')))
from eng import *
import analyze, pickle, time
from multiprocessing import Pool
def mk(tf):
    b=Bars(tf,'all'); ma={p:sma(b.c,p) for p in analyze.MAS}; hm=(b.k0%1440); t=['x %02d:%02d'%(k//60,k%60) for k in hm]; L_=[]
    for i in range(b.n):
        q={'t':t[i],'o':b.o[i],'h':b.h[i],'l':b.l[i],'c':b.c[i],'v':float(b.v[i]),'s':'day' if b.ses[i] else 'night'}
        for p in analyze.MAS: x=ma[p][i]; q[f'ma{p}']=float(x) if x==x else None
        L_.append(q)
    return b,L_
def work(a):
    tf,side,lo,hi=a; b,bars=mk(tf); bars=bars[max(0,lo-400):hi+1]; off=max(0,lo-400)
    if side<0: bars=analyze.mirror(bars)
    s=analyze.S(bars); out=[]
    for ln,sn,key in analyze.PAIRS:
        prev=False
        for K in range(max(300,lo-off-1),len(bars)):
            r=analyze.done_at(key,s,K)
            if r and not prev and K+off>=lo: out.append((ln if side>0 else sn,side,K+off))
            prev=r
    return tf,out
if __name__=='__main__':
    t0=time.time(); jobs=[]
    for tf in (15,60):
        n=Bars(tf,'all').n; step=n//8+1
        for sd in (1,-1): jobs+=[(tf,sd,i,min(n-1,i+step-1)) for i in range(0,n,step)]
    R={15:[],60:[]}
    with Pool(1) as p:
        for tf,o in p.imap_unordered(work,jobs): R[tf]+=o
    pickle.dump(R,open('pat.pkl','wb')); print({k:len(v) for k,v in R.items()},round(time.time()-t0),'秒')
