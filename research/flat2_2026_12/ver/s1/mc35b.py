"""檢查『1.5 倍暫停線約 109 年誤停一次』：81 組鄰近真的走過的那一條路 vs 重抽順序。"""
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/ver/s1')
from mc35 import *
if __name__=='__main__':
    for small in(False,True):
        with Pool(2) as P: X=P.map(one,[(p,small) for p in [None]+NB],chunksize=6)
        d=np.array([mdd(x[0]) for x in X]); print('1.5 倍' if small else '標準','現行回檔 %.1f｜81 組 中位 %.1f、最差 5%% %.1f、最差 %.1f；碰 −35%%：%d 組、−30%%：%d 組、−25%%：%d 組'%(d[0],np.median(d[1:]),np.percentile(d[1:],5),d.min(),(d[1:]<=-35).sum(),(d[1:]<=-30).sum(),(d[1:]<=-25).sum()))
        rng=np.random.default_rng(3); T_=len(X[0][0]); 
        for blk in (5,20,60,120):
            h=[];hy=[]
            for q in X[1:]:
                r=q[0]; m=len(r); s=rng.integers(0,m-blk,(300,T_//blk+1)); idx=(s[:,:,None]+np.arange(blk)).reshape(300,-1)[:,:T_]; v=np.cumprod(1+r[idx],1); dd=v/np.maximum.accumulate(np.c_[np.ones(300),v],1)[:,1:]-1; k=(dd<=-.35); t=np.where(k.any(1),k.argmax(1),T_); h.append(k.any(1).mean()); hy.append((k.any(1).sum(),t.sum()/252))
            print(f'   重抽（{blk} 天一塊，同樣 8.4 年）：碰 −35% 的比例 {np.mean(h)*100:.0f}%；換算平均 {sum(a[1] for a in hy)/max(1,sum(a[0] for a in hy)):.0f} 年一次')
