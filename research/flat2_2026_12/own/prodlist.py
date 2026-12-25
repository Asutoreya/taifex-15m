"""每個商品每年的成交量、天數；挑出夠活躍的商品。"""
import numpy as np,glob,collections,json
F=sorted(glob.glob('/tmp/claude-0/s/639170154110/scratchpad/w/all1m/*.npz')); V=collections.defaultdict(lambda:collections.defaultdict(float)); D=collections.defaultdict(lambda:collections.defaultdict(int)); Nn=collections.defaultdict(lambda:collections.defaultdict(float))
for f in F:
    y=f[-14:-10]; z=np.load(f); c=z['code']; p=z['p']; v=np.bincount(p,z['v'],minlength=len(c)); nn=np.bincount(p,z['v']*(z['key']<=301),minlength=len(c))
    for i,k in enumerate(c): V[k][y]+=v[i]; D[k][y]+=1; Nn[k][y]+=nn[i]
json.dump({k:{'v':dict(V[k]),'d':dict(D[k]),'n':dict(Nn[k])} for k in V},open('/tmp/claude-0/s/639170154110/scratchpad/w/prod.json','w'))
ys=[str(y) for y in range(2011,2024)]; T=sorted(V,key=lambda k:-sum(V[k].values()))
print('檔數',len(F),'商品',len(T)); print('商品   '+' '.join(f'{y:>7s}' for y in ys))
for k in T[:75]: print(k.ljust(6),' '.join('%7.0f'%(V[k][y]/max(D[k][y],1)) for y in ys),'｜夜盤占比%.0f%%'%(100*sum(Nn[k].values())/max(sum(V[k].values()),1)))
