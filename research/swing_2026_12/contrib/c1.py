"""每月固定投入：各種倍數 k 的每天報酬（理想部位）。k 乘在規則的全倉倍數（min(2.5,15%÷2ATR%)）、總槓桿上限 3 倍；放空 ×1.25、0050 不變。
存 _x.pkl：k → env（環境）、sig（訊號）、rule（現行規則）、fk（60 種假訊號）、old（2015/6～2018/8 的規則）。"""
import sys, os; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','regime'))
from base import *
CA=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','_cache','')
import pickle, time
FNEW,ONEW=foreign.load(R+'data/foreign.csv'),opt_foreign.load(R+'data/opt_foreign.csv'); KS=(.5,.8,1.,1.25,1.5,1.75,2.,2.5,3.)
def deco(k):
    setk(k); fl=HL.filters(T2,SPX,SOX,VIX); x=HL.decompose(T2,ES,fl['all'],FNEW,ONEW,'2018-08-20',END); e=np.array(x['env'])
    tx=[b for b in T2 if b['d']<=O1]; r=HL.rets(HL.equity(tx,HL.run(tx,ZTL,{},FL,DAYL,O0),ES,O0)); nb=[]
    for p in NB: z,o_=zz(p); q=HL.rets(HL.equity([b for b in T2 if b['d']<=END],HL.run([b for b in T2 if b['d']<=END],z,o_,FL,DAY1,S0),ES,S0)); nb.append([q[d] for d in sorted(q)])
    return k,dict(dates=x['dates'],env=e,sig=np.array(x['nb'])-e,rule=np.array(x['rule']),fk=np.array(x['fakes']),old=np.array([r[d] for d in sorted(r)]),nb=np.array(nb))
if __name__=='__main__':
    t=time.time()
    with Pool(2) as P: X=dict(P.map(deco,KS,chunksize=1))
    pickle.dump(X,open(CA+'_x.pkl','wb')); print('%.0f 秒'%(time.time()-t))
    f=lambda r:(cagr(r),mdd(r),sh(r),r.std()*252**.5*100)
    for k in KS:
        x=X[k]; a=f(x['rule']); b=f(x['old']); n=np.array([f(q) for q in x['nb']])
        print('×%.2f 2018/8～：年化%6.1f%% 回檔%6.1f%% 夏普%.2f 波動%5.1f%% ｜2015～2018 年化%5.1f%% 回檔%6.1f%% ｜81組 年化中位%5.1f 回檔中位%6.1f 最差5%%%6.1f 最差%6.1f ｜環境年%5.1f 訊號年%5.1f'%((k,)+a+b[:2]+(np.median(n[:,0]),np.median(n[:,1]),np.percentile(n[:,1],5),n[:,1].min(),x['env'].mean()*25200,x['sig'].mean()*25200)))
