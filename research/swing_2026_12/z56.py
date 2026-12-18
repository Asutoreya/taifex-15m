"""z 用 5 天 vs 6 天：差在哪幾筆、每年、訊號本身（不經過規則）的效果。"""
from page_data import *
print('=====')
res={}
for l in (3,4,5,6,7,8):
    zt,zo=zc(fr,l,60),zc(orr,l,60); Q,t2,_=rules(end='2026-12-17',ZT=zt,ZO=zo); v=account(Q,t2,mult=M); s=st(v)
    yr={};
    for d,x in [(a[0],a[1]) for a in v]: yr[d[:4]]=x
    p=1.;Y={}
    for y in sorted(yr): Y[y]=round((yr[y]/p-1)*100); p=yr[y]
    res[l]=(Q,zt,v); print(l,'天',round(s['cagr'],1),'% Sharpe',round(s['sh'],2),'回檔',round(s['dd'],1),'筆數',len(Q['txL'][1]),'平均R',round(np.mean([x['wR'] for x in Q['txL'][1]]),2),Y)
A={x['entryDate']:x for x in res[5][0]['txL'][1]}; B={x['entryDate']:x for x in res[6][0]['txL'][1]}
print('\n只在 5 天有的單（R 大到小）'); o=sorted([x for d,x in A.items() if d not in B],key=lambda x:-x['wR'])
for x in o: print(' ',x['entryDate'],x['exitDate'],x['pct'],round(x['wR'],2),x['entryWhy'][:22])
print('合計 wR',round(sum(x['wR'] for x in o),1))
print('只在 6 天有的單'); o2=sorted([x for d,x in B.items() if d not in A],key=lambda x:-x['wR'])
for x in o2: print(' ',x['entryDate'],x['exitDate'],x['pct'],round(x['wR'],2),x['entryWhy'][:22])
print('合計 wR',round(sum(x['wR'] for x in o2),1))
same=[d for d in A if d in B]; print('同一天進場',len(same),'；同一天但出場不同',sum(A[d]['exitDate']!=B[d]['exitDate'] for d in same),'wR 差',round(sum(A[d]['wR']-B[d]['wR'] for d in same),1))
# 訊號本身：所有交易日，z≥1.5 後 10/20 天報酬
i0={b['d']:i for i,b in enumerate(tx)}; O=np.array([b['o'] for b in tx])
print('\n訊號本身（2018/8 後全部交易日，隔天開盤買，持有 N 天，扣同期平均）')
base=[np.mean([(O[i+1+k]/O[i+1]-1)*100 for i in range(i0['2018-08-09'],len(tx)-k-2)]) for k in(10,20)]
for l in (4,5,6,7):
    zt=res[l][1]
    for lab,f in (('z≥1.5',lambda z:z>=1.5),('z≤−1.5',lambda z:z<=-1.5)):
        I=[i0[d] for d,z in zt.items() if d in i0 and f(z) and d>='2018-08-09' and i0[d]+22<len(tx)]
        print(f'  {l} 天 {lab}: {len(I)} 天',[round(np.mean([(O[i+1+k]/O[i+1]-1)*100 for i in I])-b,2) for k,b in zip((10,20),base)])
# 第一次穿越（真的會進場的日子）
print('\n相關：5 天 vs 6 天 z',np.corrcoef([res[5][1][d] for d in res[5][1] if d in res[6][1]],[res[6][1][d] for d in res[5][1] if d in res[6][1]])[0,1].round(3))
