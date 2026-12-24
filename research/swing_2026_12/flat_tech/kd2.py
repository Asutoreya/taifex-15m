from lab import *
from fam2 import _kd
def kd2(hi=80,lo=20,b=B60,K=K60,skiplast=True,h=1,awake=False):
    s=np.where((K>hi)&(lag(K)<=hi),1,np.where((K<lo)&(lag(K)>=lo),-1,0)); last=((b.ses==1)&(b.k1>=825))|((b.ses==0)&(b.k1>=300))
    if skiplast: s=np.where(last,0,s)
    if awake: s=np.where((b.ses==0)&(b.k1>0),0,s)
    j=np.flatnonzero(s!=0); j=j[(j>250)]; j=j[b.i1[j]+1<N]; i0=b.i1[j]+1; d=DAY[i0]; e=END[np.minimum(d+h,ND-1)]; ok=(e>i0); return i0[ok],s[j][ok],e[ok],j[ok]

def nxt_opp(i0,s):
    out=np.full(len(i0),N-1); nl=ns=N-1
    for k in range(len(i0)-1,-1,-1):
        out[k]=(ns if s[k]>0 else nl)-1
        if s[k]>0: nl=i0[k]
        else: ns=i0[k]
