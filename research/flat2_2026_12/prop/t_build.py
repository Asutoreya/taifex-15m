import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/prop')
from lib import *
import time
for k in sys.argv[1:]:
    t=time.time(); q=prod(k); print(k,'%.1fs'%(time.time()-t),'有日盤',np.isfinite(q.OP).sum(),'有夜盤',q.HN.sum(),'ATR%% 中位 %.2f'%(np.nanmedian(q.PAp)*100),'前收缺',(np.isfinite(q.OP)&~np.isfinite(q.PC0)).sum())
q=prod('TX'); i=np.flatnonzero(np.isfinite(q.OP)&np.isfinite(day_o)&~SYN); print('TX 核對：開盤報酬差',np.nanmax(abs((q.CL/q.OP)[i]/(day_c/day_o)[i]-1)), 'ATR%% 相關',np.corrcoef(np.nan_to_num(q.PAp[i][30:]),np.nan_to_num((PA/PC)[i][30:]))[0,1])
