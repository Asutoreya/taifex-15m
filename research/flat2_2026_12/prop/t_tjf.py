import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/prop')
from a1 import *
q=prod('TJF'); r,s,x,R=gap(q,cost=.0009)
for i in range(0,60,6):
    d=r[i]; print(DATES[d],'con',q.con[d],'side',s[i],'NC',q.NC[d],'PC0',q.PC0[d],'OP',q.OP[d],q.OPJ[d],'10:00',q.dC[d,74],'ent',R[i,3],R[i,4],'exit',R[i,3]+s[i]*R[i,0],'why',R[i,1],'x %.2f'%x[i],'ATR%%%.2f'%(q.PAp[d]*100), 'V',np.nansum(q.dV[d]),'dC路徑',q.dC[d,[0,30,60,90,150,200,250,299]])
