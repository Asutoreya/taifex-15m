import pickle, numpy as np, bisect
OUT,DAYS=pickle.load(open('/tmp/s5.pkl','rb'))
res=OUT[1.5]
rules_=[('R',2),('R',2.5),('R',3),('R',4),('S',6),('E',.2),('E',.25),('E',.3),('E',.35),('E',.4)]
cnt={k:[] for k in rules_}
for x in res:
    D=[d for d,_ in x['eq']]; e=np.array([v for _,v in x['eq']]); dd=e/np.maximum.accumulate(e)-1; yrs=len(e)/252
    tr=sorted([(xd,w) for _,xd,w,_,_ in x['tr'] if xd])
    hit={}; c=hi=0.; s=0
    for d,w in tr:
        c+=w; hi=max(hi,c); s=s+1 if w<0 else 0
        for L in (2,2.5,3,4):
            if ('R',L) not in hit and hi-c>L: hit[('R',L)]=d
        if ('S',6) not in hit and s>=6: hit[('S',6)]=d
    for L in (.2,.25,.3,.35,.4):
        if (dd<=-L).any(): hit[('E',L)]=D[int(np.argmax(dd<=-L))]
    full=(e[-1]**(1/yrs)-1)*100
    for k in rules_:
        if k in hit:
            i=min(bisect.bisect_left(D,hit[k]),len(D)-1); fz=(e[i]**(1/yrs)-1)*100
            cnt[k].append((hit[k],full,fz,dd[:i+1].min()*100))
for k in rules_:
    x=cnt[k]; lab={'R':f'累積 R 從高點掉 {k[1]}R','S':'連虧 6 筆','E':f'帳戶從高點 −{k[1]*100:.0f}%'}[k[0]]
    if not x: print(f'{lab}：81 組都沒碰到'); continue
    print(f"{lab}：真實訊號 81 組有 {len(x)} 組會被停（最早 {min(a for a,*_ in x)}）；停了之後空手，年化從 中位 {np.median([b for _,b,_,_ in x]):.0f}% 變 {np.median([c for _,_,c,_ in x]):.0f}%")
# 加大單是不是運氣：主參數一般單隨機抽 5 筆的平均 ≥ 加大單（不含 2026/3）的機率
main=[x for x in res if x['k']==(5,60,1.5,-1.5)][0]
big=[w/sz for e,_,w,sz,_ in main['tr'] if sz>1]; bx=[w/sz for e,_,w,sz,_ in main['tr'] if sz>1 and not e.startswith('2026-03')]
nor=np.array([w/sz for e,_,w,sz,_ in main['tr'] if sz<=1])
rng=np.random.default_rng(1); sims=np.array([rng.choice(nor,len(bx),replace=False).mean() for _ in range(20000)])
print(f'主參數：加大單 {len(big)} 筆 每單位 R {np.round(big,2)}；不含 2026/3 的 {len(bx)} 筆平均 {np.mean(bx):+.2f}；一般單 {len(nor)} 筆平均 {nor.mean():+.2f}')
print(f'  從一般單隨機抽 {len(bx)} 筆，平均 ≥ {np.mean(bx):.2f} 的機率 {np.mean(sims>=np.mean(bx))*100:.1f}%；含 2026/3（{len(big)} 筆，平均 {np.mean(big):+.2f}）：{np.mean(np.array([rng.choice(nor,len(big),replace=False).mean() for _ in range(20000)])>=np.mean(big))*100:.1f}%')
