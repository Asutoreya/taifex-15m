from zl import *
import foreign,opt_foreign,itertools
print('=======')
def nohalf(Q0,sel):
    Q=copy.deepcopy(Q0)
    for x in Q['txL'][1]+([Q['txL'][0]] if Q['txL'][0] else []):
        if x['size']<1 and sel(x):
            x['lev']=x['lev']/x['size'] if x is not Q['txL'][0] else x['lev']; x['size']=1.; x['top']=None; x['adds']=[a for a in x.get('adds',[]) if a['kind']!='topup']
    return Q
zf=lambda x:zof(x)[0]
h2=[x for x in t if x['size']<1 and zf(x)>=2]; h1=[x for x in t if x['size']<1 and not zf(x)>=2]
print('半倉單 z≥2',len(h2),np.mean([x['R'] for x in h2]).round(2),[round(x['R'],1) for x in h2],'；其他半倉',len(h1),np.mean([x['R'] for x in h1]).round(2))
line('現在',account(R_,tx,mult=M)); line('期貨 z≥2 不減半',account(nohalf(R_,lambda x:zf(x)>=2),tx,mult=M)); line('全部都不減半',account(nohalf(R_,lambda x:True),tx,mult=M))
n=len(h2); hs=[x['entryDate'] for x in h1+h2]; rng=np.random.default_rng(2); re=st(account(nohalf(R_,lambda x:zf(x)>=2),tx,mult=M)); sim=[]
for _ in range(300):
    p=set(rng.choice(hs,n,replace=False)); sim.append(st(account(nohalf(R_,lambda x:x['entryDate'] in p),tx,mult=M)))
print('隨便挑',n,'筆半倉改全倉：年化中位',np.median([s['cagr'] for s in sim]).round(1),'Sharpe 中位',np.median([s['sh'] for s in sim]).round(2),'比真的好',np.mean([s['cagr']>=re['cagr'] for s in sim]).round(3),'Sharpe',np.mean([s['sh']>=re['sh'] for s in sim]).round(3))
fr=foreign.load(data.R+'data/foreign.csv'); orr=opt_foreign.load(data.R+'data/opt_foreign.csv'); o=[]
for l,w,a,b in itertools.product((4,5,6),(40,60,90),(1.25,1.5,1.75),(-1.25,-1.5,-1.75)):
    sc=lambda z:{d:(v*1.5/a if v>0 else v*1.5/-b) for d,v in z.items()}; zt,zo=sc(zc(fr,l,w)),sc(zc(orr,l,w)); Q,t2,_=rules(end=END_,ZT=zt,ZO=zo); A=st(account(nohalf(Q,lambda x:zof(x,zt,zo)[0]>=2),t2,mult=M)); B=st(account(Q,t2,mult=M)); o.append((l,A['cagr']-B['cagr'],A['sh']-B['sh'],A['dd']-B['dd']))
o=np.array(o); print('81 組：年化差 中位',np.median(o[:,1]).round(1),'較好',(o[:,1]>0).mean().round(2),'Sharpe 差',np.median(o[:,2]).round(3),'較好',(o[:,2]>0).mean().round(2),'回檔差 中位',np.median(o[:,3]).round(1),'變差 5 點以上',(o[:,3]<-5).mean().round(2))
