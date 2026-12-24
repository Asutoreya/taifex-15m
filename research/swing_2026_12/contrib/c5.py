"""積極的方法比一比：全部部位一起放大、放大但總槓桿仍最多 3 倍、空手時多抱 0050／正2、不減半。存 _x2.pkl（同 c1 的欄位）。"""
import sys, os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import c1
from c1 import *
_ew=S.etf_weight
def seta(k=1.,mx=None,ev=.01,ecap=1.):
    setk(k); swing.MAX_LEV=3.*k if mx is None else mx
    def ew(tx,d):
        b=next((x for x in reversed(tx or []) if x['d']<=d and x.get('atr')),None); return round(min(ecap,ev/(b['atr']/b['c'])),2) if b else ecap
    S.etf_weight=ew
VAR={'現行':{},'×1.25（上限3.75）':dict(k=1.25),'×1.25、總上限3':dict(k=1.25,mx=3.),'×1.5（上限4.5）':dict(k=1.5),'×1.5、總上限3':dict(k=1.5,mx=3.),'×2、總上限3':dict(k=2.,mx=3.),
     '0050 目標波動 1.5%':dict(ev=.015),'0050 目標波動 2%':dict(ev=.02),'空手抱到 2 倍（正2）':dict(ev=.02,ecap=2.),'×1.25總上限3＋0050 1.5%':dict(k=1.25,mx=3.,ev=.015),'×1.5總上限3＋0050 2%':dict(k=1.5,mx=3.,ev=.02)}
def nohalf(f): return lambda d:(lambda q:{**q,'half':False,'size':max(1.,q.get('size',1.))} if not q['skip'] else q)(f(d))
def job(v):
    seta(**VAR[v]) if v in VAR else seta(); return v,deco2(FL)
def deco2(fl):
    x=HL.decompose(T2,ES,fl,FNEW,ONEW,'2018-08-20',END); e=np.array(x['env']); tx=[b for b in T2 if b['d']<=O1]; r=HL.rets(HL.equity(tx,HL.run(tx,ZTL,{},fl,DAYL,O0),ES,O0)); nb=[]; tn=[b for b in T2 if b['d']<=END]
    for p in NB: z,o_=zz(p); q=HL.rets(HL.equity(tn,HL.run(tn,z,o_,fl,DAY1,S0),ES,S0)); nb.append([q[d] for d in sorted(q)])
    return dict(dates=x['dates'],env=e,sig=np.array(x['nb'])-e,rule=np.array(x['rule']),fk=np.array(x['fakes']),old=np.array([r[d] for d in sorted(r)]),nb=np.array(nb))
if __name__=='__main__':
    t=time.time()
    with Pool(2) as P: X=dict(P.map(job,list(VAR),chunksize=1))
    pickle.dump(X,open(CA+'_x2.pkl','wb')); print('%.0f 秒'%(time.time()-t)); f=lambda r:(cagr(r),mdd(r),sh(r),r.std()*252**.5*100)
    for v in VAR:
        x=X[v]; a=f(x['rule']); b=f(x['old']); n=np.array([f(q) for q in x['nb']]); fk=np.array([f(q) for q in x['fk']])
        print('%-22s 2018/8～：年化%6.1f%% 回檔%6.1f%% 夏普%.2f 波動%5.1f%% ｜2015～2018 年化%5.1f%% 回檔%6.1f%% 夏普%.2f ｜81組 年化中位%6.1f 回檔中位%6.1f 最差5%%%6.1f 夏普%.2f ｜假訊號 年化中位%5.1f 回檔中位%6.1f 夏普%.2f'%((v,)+a+b[:3]+(np.median(n[:,0]),np.median(n[:,1]),np.percentile(n[:,1],5),np.median(n[:,2]),np.median(fk[:,0]),np.median(fk[:,1]),np.median(fk[:,2]))))
