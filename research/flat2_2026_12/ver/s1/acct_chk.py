import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/ver/s1')
from acct import *
for seg in('new','old'):
    R_,tx,st0=bt(seg); a=account(R_,tx,cap=4e9,mult=10.,start=st0); b=A2(R_,tx,st0); print(seg,'和原函式最大差',max(abs(x[1]/y[1]-1) for x,y in zip(a,b))); pr(seg,b)
