import sys, os; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','health'))
from common import *
W=os.environ.get('TECHW',os.path.join(os.path.dirname(os.path.abspath(__file__)),'_cache'))+'/'      # common 裡也有 W，要放在後面
import json
out={}
for seg in ('old','new'):
    st=state(seg); ds=sorted(st); fut=[st[d][0] in('long','post','short') for d in ds]   # 有台指部位
    runs=[]; k=0
    for i,f in enumerate(fut+[True]):
        if not f: k+=1
        elif k: runs.append((ds[i-k],k)); k=0
    L=np.array([r[1] for r in runs]); n=len(ds)
    print(seg,ds[0],ds[-1],'交易日',n,'空手日',sum(not f for f in fut),'%.0f%%'%(100*np.mean([not f for f in fut])),'空手段數',len(L),'長度 中位',np.median(L),'平均 %.1f'%L.mean(),'分位25/75/90',np.percentile(L,[25,75,90]),'最長',L.max())
    for a in (1,2,3,5,8,13,20): print('  段長≥%d 天：%d 段，佔空手日 %.0f%%'%(a,(L>=a).sum(),100*L[L>=a].sum()/L.sum()))
    # 事前角度：今天空手，接下來還會空手幾天（含今天）
    rem=[]; 
    for i in range(n):
        if fut[i]: continue
        j=i
        while j<n and not fut[j]: j+=1
        rem.append(j-i)
    rem=np.array(rem); print('  站在任一空手日，後面還能空手：中位 %d 天；至少再 2 天 %.0f%%、3 天 %.0f%%、5 天 %.0f%%、10 天 %.0f%%'%(np.median(rem),*(100*np.mean(rem>=k) for k in(2,3,5,10))))
    c={b['d']:b for b in TX}; r=lambda d:c[d]['c']/c[d]['o']-1
    dd=[d for d in ds if d in c]; idx={d:i for i,d in enumerate(dd)}
    full=np.array([c[dd[i]]['c']/c[dd[i-1]]['c']-1 for i in range(1,len(dd))]); fl=np.array([st[dd[i]][0] not in('long','post','short') for i in range(1,len(dd))])
    print('  台指日報酬：空手日平均 %.3f%%（標準差 %.2f）、有部位日 %.3f%%；空手日日盤 %.3f%%'%(full[fl].mean()*100,full[fl].std()*100,full[~fl].mean()*100,np.mean([r(d) for d in dd if st[d][0] not in('long','post','short')])*100))
    for d in ds: out[d]=[st[d][0],round(float(st[d][1]),3)]
json.dump(out,open(W+'state.json','w'))
from collections import Counter
print(Counter(v[0] for v in out.values()))
