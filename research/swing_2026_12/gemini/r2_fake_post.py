"""第二輪：假訊號 1998～2026，現在的規則（200 日線半倉＋VIX 加大＋季線＋美股濾網），放空 ×1.0 vs ×1.25；
另外記錄累積 R 第一次跌破 −3R／−4R（從高點算）那一刻，帳戶已經回檔多少、之後還會再跌多少。"""
import sys; sys.path.insert(0,'/home/claude/work/st')
exec(open('t4.py').read().split("VAR=[")[0].replace("print('=====')",""))
print('=====')
def run(seed,pk):
    SG.LIVE_START=START; R_=SG.run_rules(TXS,LB.SX,fake(seed),{},{},wrap(mkf(True,True),'fake','half'))
    v=account(R_,TXS,cap=4e6,mult=10.,start=START,post_k=pk); D=[x[0] for x in v]; e=np.array([x[1] for x in v])
    pk_=np.maximum.accumulate(e); dd=e/pk_-1
    ev={}
    c=hi=0.
    for t in sorted(R_['txL'][1],key=lambda t:t['exitDate']):
        c+=t['wR']; hi=max(hi,c)
        for L in (3,4):
            if L not in ev and hi-c>L:
                i=min(bisect.bisect_left(D,t['exitDate']),len(D)-1)
                later=dd[i:].min() if i<len(dd) else dd[i]
                # 之後的最低點：到下一次創新高為止
                j=i
                while j<len(e) and e[j]<pk_[i]: j+=1
                ev[L]=(dd[i]*100,(e[i:j].min()/e[i]-1)*100 if j>i else 0.,D[i])
    return dict(dd=dd.min()*100,w=[wdd(v,a,b) for _,a,b in WIN],ev=ev)
N=60
for pk in (1.0,1.25):
    res=[run(s,pk) for s in range(N)]; dd=np.array([r['dd'] for r in res]); W=np.array([r['w'] for r in res])
    print(f'放空 ×{pk}：全期回檔中位 {np.median(dd):.1f}% 最差 10% {np.percentile(dd,10):.1f}%｜網路泡沫 {np.median(W[:,0]):.1f}% 金融海嘯 {np.median(W[:,1]):.1f}%（最差 10% {np.percentile(W[:,1],10):.1f}%）2022 {np.median(W[:,6]):.1f}%')
    if pk==1.25:
        for L in (3,4):
            x=[r['ev'][L] for r in res if L in r['ev']]
            a=np.array([y[0] for y in x]); b=np.array([y[1] for y in x])
            print(f'   撞到 −{L}R 線：{len(x)}/{N} 組。那一刻帳戶已回檔 中位 {np.median(a):.1f}%、最差 10% {np.percentile(a,10):.1f}%；之後到回到前高前還會再跌 中位 {np.median(b):.1f}%、最差 10% {np.percentile(b,10):.1f}%')
