import numpy as np
S='/tmp/claude-0/s/639170154110/scratchpad/'
z=np.load(S+'w/tech/tx1m.npz',allow_pickle=True)
for k in z.files: print(k,z[k].shape,z[k].dtype)
f=z['fac']; print(f[-3:]); d=z['dates']; se=z['sett']
print('syn',z['syn'][:5],len(z['syn'])); 
# 換月係數：每天 (夜,日) 兩個係數，看在哪裡變
ch=[(str(d[i]),'夜→日' if f[i,0]!=f[i,1] else '',f[i-1,1]/f[i,0]) for i in range(1,len(d)) if f[i,0]!=f[i-1,1] or f[i,0]!=f[i,1]]
print(len(ch),ch[-14:]); print([str(d[i]) for i in se[-6:]])
