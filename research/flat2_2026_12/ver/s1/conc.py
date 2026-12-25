"""集中風險：各來源貢獻、最好 5／10 筆拿掉、逐年、81 組鄰近。"""
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/ver/s1')
from acct import *
import collections
def cg(r): return (np.prod(1+np.asarray(r))**(252/len(r))-1)*100
for seg in('new','old'):
    R_,tx,st0=bt(seg); pt={}; A=A2(R_,tx,st0,parts=pt); print('\n==',seg); base=pr('基準',A); r=dict(zip([a[0] for a in A],daily(A))); tot=np.log1p(np.array(list(r.values()))).sum()
    for k,v in pt.items(): x=np.array(list(v.values())); print(f'  {k:6s} 天數 {len(x):5d}  對數報酬占比 {np.log1p(x).sum()/tot*100:5.1f}%  那些天自己的夏普 {sh(x):.2f}  平均每天 {x.mean()*100:+.3f}%')
    # 每一段部位（多單＋反手放空）的貢獻
    seqs=[]; keys=sorted(r); 
    for t in R_['txL'][1]: 
        g=sum(np.log1p(r[d]) for d in keys if t['entryDate']<=d<=(t['exitDate'] if '停損' in t['why'] else max(k for k in keys if k<t['exitDate']))); seqs.append((g,'多',t['entryDate'],t['exitDate']))
    for t in R_['runs']:
        g=sum(np.log1p(pt['post'][d]) for d in keys if t['entryDate']<=d<=t['exitDate'] and d in pt['post']); seqs.append((g,'空',t['entryDate'],t['exitDate']))
    seqs.sort(reverse=True); print('  單最好 8 筆（對數報酬）',[(k,a,round((np.exp(g)-1)*100)) for g,k,a,b in seqs[:8]]); print('  最差 5 筆',[(k,a,round((np.exp(g)-1)*100)) for g,k,a,b in seqs[-5:]])
    for n in (5,10,20):
        L={a for g,k,a,b in seqs[:n] if k=='多'}; Pp={a for g,k,a,b in seqs[:n] if k=='空'}; pr(f'拿掉最好 {n} 筆（多 {len(L)}、空 {len(Pp)}；那段空著）',A2(R_,tx,st0,skip=L,skip_post=Pp))
    n=len(seqs); w=seqs[-10:]; L={a for g,k,a,b in w if k=='多'}; Pp={a for g,k,a,b in w if k=='空'}; pr('對照：拿掉最差 10 筆',A2(R_,tx,st0,skip=L,skip_post=Pp))
    pr('只有多單（沒有反手放空、沒有 0050）',A2(R_,tx,st0,skip_post={x['entryDate'] for x in R_['runs']},sw=0)); pr('多單＋0050（沒有反手放空）',A2(R_,tx,st0,skip_post={x['entryDate'] for x in R_['runs']})); pr('只有反手放空',A2(R_,tx,st0,skip={x['entryDate'] for x in R_['txL'][1]},sw=0)); pr('只有 0050',A2(R_,tx,st0,skip={x['entryDate'] for x in R_['txL'][1]},skip_post={x['entryDate'] for x in R_['runs']}))
    Y=collections.defaultdict(list); [Y[d[:4]].append(v) for d,v in r.items()]; print('  逐年 %：',{y:round((np.prod(1+np.array(v))-1)*100) for y,v in Y.items()})
    if seg=='new':
        d50={d:e0[d][3] for d in e0}; ks=[d for d in keys if d in d50]; h=collections.OrderedDict()
        for y in sorted({k[:4] for k in ks}): q=[k for k in ks if k[:4]==y]; b=[k for k in d50 if k<q[0]]; h[y]=round((d50[q[-1]]/d50[max(b)]-1)*100)
        print('  0050 逐年 %：',dict(h))
