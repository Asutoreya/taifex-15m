import zl
from zl import *
import foreign, opt_foreign, itertools
print('=======')
fr=foreign.load(data.R+'data/foreign.csv'); orr=opt_foreign.load(data.R+'data/opt_foreign.csv')
# 1 拿掉最好的單
zz,rr=Z[fut,0],r[fut]; hi=zz>=2; o=np.sort(rr[hi])[::-1]; print('期貨 z≥2 逐筆R',o.round(1)); print('拿掉最好 1/2/3 筆平均',[o[k:].mean().round(2) for k in(1,2,3)],'；<2 組拿掉最好 1/2/3',[np.sort(rr[~hi])[::-1][k:].mean().round(2) for k in(1,2,3)])
print('年份',[(t[i]['entryDate'],round(Z[i,0],2),round(r[i],1)) for i in range(len(t)) if fut[i] and Z[i,0]>=2])
# 進場時波動、美股濾網、平均持有
for nm,m in(('≥2',hi),('<2',~hi)):
    q=[t[i] for i in np.where(fut)[0][m]]; print(nm,'半倉比例',np.mean([x['size']<1 for x in q]).round(2),'目標槓桿',np.mean([x['lev']/x['size'] for x in q]).round(2),'漲跌%',np.mean([x['pct'] for x in q]).round(2),'碰停損比例',np.mean(['停損' in x['why'] for x in q]).round(2))
# 2 所有交易日：z 分組後 5/10/20 天
i0={b['d']:i for i,b in enumerate(tx)}; O=np.array([b['o'] for b in tx])
print('全部交易日（有重疊）'); base=None
for a,b in((-9,1.5),(1.5,1.75),(1.75,2),(2,2.5),(2.5,9)):
    I=[i0[d] for d,z in ZT.items() if d in i0 and a<=z<b and i0[d]+21<len(tx) and d>='2018-08-01']; print(f'  z {a}~{b}: {len(I)} 天',[round(np.mean([(O[i+1+k]/O[i+1]-1)*100 for i in I]),2) for k in(5,10,20)])
# 3 81 組鄰近參數：高 z 組 vs 低 z 組（門檻＝進場門檻×4/3）
out=[]
for l,w,a,b in itertools.product((4,5,6),(40,60,90),(1.25,1.5,1.75),(-1.25,-1.5,-1.75)):
    sc=lambda z:{d:(v*1.5/a if v>0 else v*1.5/-b) for d,v in z.items()}; zt,zo=sc(zc(fr,l,w)),sc(zc(orr,l,w)); Q,t2,_=rules(end=END_,ZT=zt,ZO=zo); u=Q['txL'][1]; g=np.array([zof(x,zt,zo)[0] for x in u]); R2=np.array([x['R'] for x in u]); f=g>=1.5
    h=f&(g>=2); e=f&(g<2); d1=R2[h].mean()-R2[e].mean()
    zfn=lambda x:zof(x,zt,zo)[0]; k=lambda x:1.5 if zfn(x)>=2 else 1.; mn=np.mean([k(x) for x in u]); A=st(account(scaled(Q,k),t2,mult=M)); B=st(account(scaled(Q,lambda x:mn),t2,mult=M)); out.append((l,w,d1,A['sh']-B['sh'],A['dd']-B['dd'],A['cagr']-B['cagr'],h.sum(),e.sum()))
o=np.array(out); print('81 組：高z組−低z組 R 中位',np.median(o[:,2]).round(2),'為正的比例',(o[:,2]>0).mean().round(2),'；比同平均槓桿 Sharpe 差中位',np.median(o[:,3]).round(3),'較好比例',(o[:,3]>0).mean().round(2),'；回檔差中位',np.median(o[:,4]).round(2),'；年化差中位',np.median(o[:,5]).round(2))
for l in(4,5,6): m=o[:,0]==l; print('  z 天數',l,'R 差中位',np.median(o[m,2]).round(2),'Sharpe 差',np.median(o[m,3]).round(3),'正比例',(o[m,2]>0).mean().round(2))
# 4 只看期貨 z 的帳戶，含打亂檢定
zf=lambda x:zof(x)[0]
print('只有期貨 z≥2 加大')
for h in(1.25,1.5):
    k=lambda x:h if zf(x)>=2 else 1.; mn=np.mean([k(x) for x in t]); line(f'×{h}',account(scaled(R_,k),tx,mult=M)); line(f'   每筆 ×{mn:.2f}',account(scaled(R_,lambda x:mn),tx,mult=M))
rng=np.random.default_rng(5); n=int(sum(zf(x)>=2 for x in t)); real=st(account(scaled(R_,lambda x:1.5 if zf(x)>=2 else 1.),tx,mult=M)); sim=[]
ids=[x['entryDate'] for x in t]
for _ in range(300):
    pick=set(rng.choice(ids,n,replace=False)); sim.append(st(account(scaled(R_,lambda x:1.5 if x['entryDate'] in pick else 1.),tx,mult=M)))
print('隨便挑',n,'筆加大 1.5 倍：年化中位',np.median([s['cagr'] for s in sim]).round(1),'比真的好的比例',np.mean([s['cagr']>=real['cagr'] for s in sim]).round(3),'Sharpe 更好的比例',np.mean([s['sh']>=real['sh'] for s in sim]).round(3))
# 5 風險
L=[x['lev']*1.5 for x in t if zf(x)>=2]; print('加大後槓桿 最大',max(L),'平均',np.mean(L).round(2),'一次停損最多虧%',max(x['lev']*1.5*2*[b['atr'] for b in tx if b['d']<x['entryDate']][-1]/x['entry']*100 for x in t if zf(x)>=2))
