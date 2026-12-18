from gz import *
print('=====')
def zavg(ls,w=60,src=fr):
    zs=[zc(src,l,w) for l in ls]; ds=set.intersection(*[set(z) for z in zs]); return {d:round(float(np.mean([z[d] for z in zs])),2) for d in ds}
ZA={w:(zavg((4,5,6,7),w),zavg((4,5,6,7),w,orr)) for w in (40,60,90)}
za=ZA[60][0]; z5=Z[(5,60)][0]; com=[d for d in za if d in z5 and d>='2018-08-01']
print('平均 z 的標準差',np.std([za[d] for d in com]).round(2),'5 天 z',np.std([z5[d] for d in com]).round(2),'相關',np.corrcoef([za[d] for d in com],[z5[d] for d in com])[0,1].round(2))
ref=sim(*Z[(5,60)],'bin')[1]
for w in (40,60,90):
    v,ex,n=sim(*ZA[w],'bin'); show(f'4～7 天平均 z（標準差 {w} 天），{n} 筆',rets(v),ex,ref)
# 平均 z 的門檻小改
def scale(Zp,a,b): return {d:(x*1.5/a if x>0 else x*1.5/-b) for d,x in Zp.items()}
sh=[]
for a in (1.25,1.5,1.75):
    for b in (-1.25,-1.5,-1.75):
        for w in (40,60,90):
            zt,zo=ZA[w]; sh.append(stats(rets(sim(scale(zt,a,b),scale(zo,a,b),'bin')[0])))
print('平均 z 的 27 組鄰居：Sharpe 中位',np.median([s['sh'] for s in sh]).round(2),'最差',np.min([s['sh'] for s in sh]).round(2),'回檔中位',np.median([s['dd'] for s in sh]).round(1),'年化中位',np.median([s['cagr'] for s in sh]).round(1))
sh5=[]
for a in (1.25,1.5,1.75):
    for b in (-1.25,-1.5,-1.75):
        for w in (40,60,90):
            zt,zo=Z[(5,w)]; sh5.append(stats(rets(sim(scale(zt,a,b),scale(zo,a,b),'bin')[0])))
print('只看 5 天的 27 組鄰居：Sharpe 中位',np.median([s['sh'] for s in sh5]).round(2),'最差',np.min([s['sh'] for s in sh5]).round(2),'回檔中位',np.median([s['dd'] for s in sh5]).round(1),'年化中位',np.median([s['cagr'] for s in sh5]).round(1))
for a,b in (('2018-08-09','2022-09-30'),('2022-10-01','2026-12-17')):
    print(' ',a[:7],'～',b[:7],'5 天',round(stats(rets(sim(*Z[(5,60)],'bin',start=a,end=b)[0]))['sh'],2),'平均 z',round(stats(rets(sim(*ZA[60],'bin',start=a,end=b)[0]))['sh'],2),'四份分散',round(stats(ens([rets(sim(*Z[(l,60)],'bin',start=a,end=b)[0]) for l in (4,5,6,7)]))['sh'],2))
# 用線上規則、實際口數
print('\n實際口數（線上規則全套：正2 補零頭、0050、放空 2 天、補倉、補口數）')
M_=10*36915/10700
for cap in (4e5,8e4):
    R5,tx5,_=rules(end='2026-12-17'); a5=account(R5,tx5,cap=cap,mult=M_)
    RA,txa,_=rules(end='2026-12-17',ZT=ZA[60][0],ZO=ZA[60][1]); aa=account(RA,txa,cap=cap,mult=M_)
    subs=[]
    for l in (4,5,6,7):
        Rl,txl,_=rules(end='2026-12-17',ZT=Z[(l,60)][0],ZO=Z[(l,60)][1]); subs.append(account(Rl,txl,cap=cap/4,mult=M_))
    ds=[x[0] for x in subs[0]]; four=[(d,sum(s[i][1] for s in subs)/4) for i,d in enumerate(ds)]
    k=cap/1e4
    for lab,v in (('現行 5 天',a5),('4～7 天平均 z',aa),('分成 4 份帳戶',four)):
        s=st(v); print(f'  {k:.0f} 萬 {lab:14s} → {s["fin"]*cap/4e5:7.0f} 萬  年化 {s["cagr"]:5.1f}%  Sharpe {s["sh"]:.2f}  回檔 {s["dd"]:.1f}%')
    print('  平均 z 進場筆數',len(RA['txL'][1]),'現行',len(R5['txL'][1]))
