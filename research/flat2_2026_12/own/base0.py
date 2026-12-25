import sys,os,time,json,collections
RB='/tmp/claude-0/s/639170154110/scratchpad/rb/'
os.environ['OLDF']='/tmp/claude-0/s/639170154110/scratchpad/w/oldf'
sys.path.insert(0,RB+'research/swing_2026_12/health')
t0=time.time()
from common import *
print('import',round(time.time()-t0,1))
for seg in('new','old'):
    t0=time.time(); R_,tx,st0=bt(seg)
    A=account(R_,tx,cap=4e9,mult=10.,start=st0); line(seg,A); print(' ',len(A),A[0][0],A[-1][0],'time',round(time.time()-t0,1))
    s=state(seg); print('  ',dict(collections.Counter(v[0] for v in s.values())))
