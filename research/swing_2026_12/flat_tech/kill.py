from v2 import *
R=sysv(); setA=set(gapsig(.2,600)[0].tolist()); isA=np.array([int(i) in setA for i in R[:,0]]); RA=sysv(use='A')
rng=np.random.default_rng(7)
def sim_dd(x,edge,n,K=20000,bl=5):
    y=x-x.mean()*(1-edge); m=len(y); st=rng.integers(0,m,(K,n//bl+1)); idx=((st[:,:,None]+np.arange(bl))%m).reshape(K,-1)[:,:n]; eq=np.cumsum(y[idx],1); dd=(eq-np.maximum.accumulate(np.c_[np.zeros(K),eq],1)[:,1:]); return eq[:,-1],dd.min(1)
for nm,x in (('A+B',xr(R)),('只有 A',xr(RA))):
    print(nm,'標準差 %.2f ATR，平均 %.3f'%(x.std(),x.mean()))
    for n in (25,50,100,200):
        for ed in (1,.6,0):
            tot,dd=sim_dd(x,ed,n); print('  %3d 筆 優勢×%.1f 總損益 5/50/95%%：%5.1f %5.1f %5.1f ｜賠錢機率 %2.0f%% ｜最大回檔中位 %.1f 最差5%% %.1f ｜碰 -3 -4 -5 -6 -8 -10：'%((n,ed)+tuple(np.percentile(tot,[5,50,95]))+(100*(tot<0).mean(),np.median(dd),np.percentile(dd,5))),' '.join('%.0f%%'%(100*(dd<=-k).mean()) for k in (3,4,5,6,8,10)))
