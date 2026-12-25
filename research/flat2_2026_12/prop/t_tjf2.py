import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/prop')
from a1 import *
import glob
q=prod('TJF'); A=q.PAp*q.NC
a=(q.OP-q.NC)/A; b=(q.dC[:,74]-q.OP)/A; c=(q.dC[:,298]-q.dC[:,74])/A; m=np.isfinite(a)&np.isfinite(b)&np.isfinite(c)
print('TJF n',m.sum(),'corr gap→10-1344 %.3f'%np.corrcoef(a[m],c[m])[0,1],'corr 0845-10→10-1344 %.3f'%np.corrcoef(b[m],c[m])[0,1],'std',a[m].std(),b[m].std(),c[m].std(),'平均',a[m].mean(),b[m].mean(),c[m].mean())
r,s,x,R=gap(q,cost=0.); print(desc(x,'無成本')); 
# 和 OANDA JP225 比
import pandas as pd
fs=sorted(glob.glob('/home/user/futuresharks/financial-data/pyfinancialdata/data/currencies/oanda/JP225_USD/*/*'))[:3]; print(fs); print(open(fs[0]).read(400))
