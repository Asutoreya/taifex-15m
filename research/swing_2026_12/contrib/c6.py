"""只放大「還沒到上限」的時候：全倉目標＝min(2.5k, 15%k÷2ATR%)，但多單總槓桿仍最多 3 倍、外資轉空後放空仍最多 3.125 倍（和現在的規則一樣）。
k<1 就是整個縮小。存 _x3.pkl（欄位同 c1）。"""
import sys, os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from c5 import *
import inspect
src=inspect.getsource(HL.equity); a="v = eq * swing.lev_cap(o, p[\"atr\"]) * post_k / o"; assert a in src
src=src.replace(a,"v = eq * min(swing.lev_cap(o, p[\"atr\"]) * post_k, 2.5 * post_k) / o")
exec(src,HL.__dict__)          # health.equity 換成「放空有上限」的版本（k≤1 時和原本一樣）
K3=(.5,.8,1.,1.1,1.25,1.5,1.75,2.)
def job3(k): seta(k=k,mx=min(3.,3.*max(k,1.)) if k>=1 else 3.*k); return k,deco2(FL)
if __name__=='__main__':
    t=time.time()
    with Pool(2) as P: X=dict(P.map(job3,K3,chunksize=1))
    pickle.dump(X,open(CA+'_x3.pkl','wb')); print('%.0f 秒'%(time.time()-t)); f=lambda r:(cagr(r),mdd(r),sh(r),r.std()*252**.5*100)
    for v in K3:
        x=X[v]; a=f(x['rule']); b=f(x['old']); n=np.array([f(q) for q in x['nb']]); fk=np.array([f(q) for q in x['fk']])
        print('×%.2f 2018/8～：年化%6.1f%% 回檔%6.1f%% 夏普%.2f 最差一天%.1f%% ｜2015～2018 年化%5.1f%% 回檔%6.1f%% ｜81組 年化中位%6.1f 回檔中位%6.1f 最差5%%%6.1f ≤−35%%:%d組 夏普%.2f ｜假訊號 年化中位%5.1f 回檔中位%6.1f'%((v,)+a[:3]+(x['rule'].min()*100,)+b[:2]+(np.median(n[:,0]),np.median(n[:,1]),np.percentile(n[:,1],5),(n[:,1]<=-35).sum(),np.median(n[:,2]),np.median(fk[:,0]),np.median(fk[:,1]))))
