from eng import *
from base import ED,ea
atrp=A/C
def mak(n_):
    m={ED[i]:ea[i-n_+1:i+1].mean() for i in range(n_-1,len(ED))}
    return np.array([1. if (d in m and d in E and E[d][3]>m[d]) else 0. for d in D])
def vs(x,cap=1.,w=SW0): return w*np.minimum(cap,x/np.where(np.isnan(atrp),1,atrp))
zv=np.array([ZT.get(d,np.nan) for d in D])
def bear(nn,th=-1.5,w=SW0):
    w=w.copy()
    for j in range(S0,n):
        if np.nanmin(np.append(zv[max(0,j-nn+1):j+1],9))<=th: w[j]=0
    return w
def lastx(w=SW0):
    w=w.copy(); s=0
    for j in range(S0,n):
        if zv[j]>=1.5: s=1
        elif zv[j]<=-1.5: s=-1
        if s<0: w[j]=0
    return w
