from v2 import *
def rnd(seed,fl,use):
    kb=kd2(80,20,B60,K60,True,1,True); ga=gapsig(.2,600); P=[]
    if 'B' in use: m=APD[DAY[kb[0]]]<=2; P.append((kb[0][m],kb[1][m],kb[2][m],np.full(m.sum(),.75),np.full(m.sum(),.5)))
    if 'A' in use: P.append((ga[0],ga[1],ga[2],np.full(len(ga[0]),.75),np.full(len(ga[0]),1.5)))
    i,s,e,sl,tp=[np.concatenate(q) for q in zip(*P)]
    if seed is not None: s=s*np.random.default_rng(seed).choice(np.array([-1,1]),ND)[DAY[i]]
    f,kn=flat_at(i); m=(f&kn) if fl else np.ones(len(i),bool); i,s,e,sl,tp=[q[m] for q in (i,s,e,sl,tp)]; e=force(i,e) if fl else e; ok=(e>i)&np.isfinite(A[DAY[i]]); i,s,e,sl,tp=[q[ok] for q in (i,s,e,sl,tp)]; a=A[DAY[i]]; return run(i,s,sl*a,tp*a,e)
K=2000
for use in ('AB','A','B'):
    for fl in (True,False):
        r=np.array([(100*(x>0).mean(),x.mean()) for x in (xr(rnd(k,fl,use)) for k in range(K))]); x=xr(rnd(None,fl,use)); print(use,'空手' if fl else '全部','真的 %d 筆 勝率 %.1f%% 每筆 %+.3f'%(len(x),100*(x>0).mean(),x.mean()),'｜丟硬幣 勝率 %.1f%%（%.1f～%.1f）每筆 %+.3f（%.3f～%.3f）'%(r[:,0].mean(),*np.percentile(r[:,0],[2.5,97.5]),r[:,1].mean(),*np.percentile(r[:,1],[2.5,97.5])),'｜%d 次裡贏過真的：勝率 %d、每筆 %d'%(K,(r[:,0]>=100*(x>0).mean()).sum(),(r[:,1]>=x.mean()).sum()),flush=True)
