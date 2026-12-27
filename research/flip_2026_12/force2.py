"""「訊號當天外資單日買賣 ≥ c 倍標準差 → 加大 1.5 倍」：同一套標準（同平均倍數、三段、81 組、隨機挑單）。這是看過 force.py 之後才加的，不是事先寫好的。
用法：python force2.py seg｜nb new｜nb old｜rand"""
from acct import *
K1={d:v['k'] for d,v in DAYL.items()}; CS=(.5,1.,1.5,2.)
def pick(R_,tx,kw,c):
    """進場日 → 訊號日順著方向的單日變化 ≥ c"""
    pv_={tx[i]['d']:tx[i-1]['d'] for i in range(1,len(tx))}; s=1 if kw=='kl' else -1
    ids=[t['entryDate'] for t in R_['txL'][1]] if kw=='kl' else [r['entryDate'] for r in R_['runs']]
    return {d:K1.get(pv_[d],0)*s>=c for d in ids}
def pr2(R_,tx,s0,g,kw,k=1.5):
    f=lambda d:k if g.get(d) else 1.; m=np.mean([f(d) for d in g]) if g else 1.; return s4(A(R_,tx,s0,**{kw:f})),s4(A(R_,tx,s0,**{kw:lambda d:m}))
def nb2(a):
    seg,p=a; z,o=zz(p); R_,tx,s0=run(seg,z,o); out=[]
    for kw in ('kl','kp'):
        src=lR(R_) if kw=='kl' else ppct(R_)
        for c in CS: g=pick(R_,tx,kw,c); x,y=pr2(R_,tx,s0,g,kw); h=[src[d] for d in src if g[d]]; l=[src[d] for d in src if not g[d]]; out.append(list(x-y)+[np.mean(h)-np.mean(l) if h and l else np.nan,len(h)])
    return out
def rn2(a): kw,seed=a; R_,tx,s0=C2; g=pick(R_,tx,kw,1.); ids=list(g); p=set(np.random.default_rng(seed).choice(ids,sum(g.values()),replace=False)); return s4(A(R_,tx,s0,**{kw:lambda d:1.5 if d in p else 1.}))
if __name__=='__main__':
    m=sys.argv[1]
    if m=='seg':
        rng=np.random.default_rng(1); al={'kl':[],'kp':[]}
        for seg in ('old','new'):
            R_,tx,s0=run(seg)
            for kw in al:
                src=lR(R_) if kw=='kl' else ppct(R_); pv_={tx[i]['d']:tx[i-1]['d'] for i in range(1,len(tx))}; al[kw]+=[(d,K1.get(pv_[d],0)*(1 if kw=='kl' else -1),v) for d,v in src.items()]
                for c in (1.,): x,y=pr2(R_,tx,s0,pick(R_,tx,kw,c),kw); print(seg,'多單' if kw=='kl' else '放空',f'單日 ≥{c} 倍加大 1.5：{x[0]:.1f}／{x[1]:.3f}／{x[2]:.1f}｜同平均 {y[0]:.1f}／{y[1]:.3f}／{y[2]:.1f}')
        for kw,u in (('kl','R'),('kp','%')):
            for lab,a,b in (('全部','','2099'),('2015/6～2018/8','','2018-08-08'),('2018/8～2022/9','2018-08-08','2022-10-01'),('2022/10～2026/12','2022-10-01','2099')):
                X=[x for x in al[kw] if a<=x[0]<b]; print('  ','多單' if kw=='kl' else '放空',lab,'｜'.join(f'≥{c}：{sum(x[1]>=c for x in X)} 筆 {np.mean([x[2] for x in X if x[1]>=c] or [np.nan]):+.2f}{u}，其他 {np.mean([x[2] for x in X if x[1]<c] or [np.nan]):+.2f}{u}' for c in CS))
    if m=='nb':
        with Pool(2) as P: M=np.array(P.map(nb2,[(sys.argv[2],p) for p in NB],chunksize=3),float)
        for j,(kw,c) in enumerate([(kw,c) for kw in ('多單','放空') for c in CS]): d=M[:,j]; print(sys.argv[2],f'{kw} ≥{c}（中位 {np.median(d[:,4]):.0f} 筆）每筆差 {np.nanmedian(d[:,3]):+.2f}（{np.nanmean(d[:,3]>0)*100:.0f}% 較好）｜×1.5 比同平均 年化 {np.median(d[:,0]):+.1f}（{np.mean(d[:,0]>0)*100:.0f}%） 夏普 {np.median(d[:,1]):+.3f}（{np.mean(d[:,1]>0)*100:.0f}%） 回檔 {np.median(d[:,2]):+.1f}（{np.mean(d[:,2]>0)*100:.0f}%）')
    if m=='rand':
        C2=run('new')
        with Pool(2) as P:
            for kw,nm in (('kl','多單'),('kp','放空')): x=pr2(*C2,pick(C2[0],C2[1],kw,1.),kw)[0]; q=np.array(P.map(rn2,[(kw,s) for s in range(300)],chunksize=20)); print(nm,f'單日 ≥1 倍 ×1.5 真的 {x[0]:.1f}／{x[1]:.3f}；隨機 300 次中位 {np.median(q[:,0]):.1f}／{np.median(q[:,1]):.3f}，年化贏過真的 {np.mean(q[:,0]>=x[0])*100:.0f}%、夏普 {np.mean(q[:,1]>=x[1])*100:.0f}%')
