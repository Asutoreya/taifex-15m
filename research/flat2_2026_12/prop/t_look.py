import numpy as np,sys
PK='/tmp/claude-0/s/639170154110/scratchpad/w/pack/'
for k in ('TX','TE','TF','XIF','T5F','UDF','UNF','SPF','TGF','BRF','TJF','CDF','QFF','RTF','XEF','XJF','ZEF','ZFF'):
    z=np.load(PK+f'p_{k}.npz',allow_pickle=False); d=z['d']; key=z['key']; D=z['dates']; nd=len(np.unique(d)); ngt=key<=300
    dn=np.unique(d[ngt]); pm=len(d[~ngt])/max(len(np.unique(d[~ngt])),1); pn=len(d[ngt])/max(len(dn),1)
    print(k,len(d),'天',nd,D[d.min()],D[d.max()],'日盤每天有成交分鐘 %.0f 夜盤天數 %d 每天 %.0f'%(pm,len(dn),pn),'夜盤起',D[dn.min()] if len(dn) else '-', 'dc',z['dc'].shape, 'key',key.min(),key.max())
