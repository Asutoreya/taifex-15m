"""小資金檔的上限要放到多少：倍數 ×1.25／×1.5，總槓桿上限 3、3.375、3.75、4.5 倍（多單和放空同一個上限）。存 _x4.pkl，再用 c8 的方法比「低於 100 萬用這個、以上照規則」。"""
import sys, os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from c5 import *
import inspect
src=inspect.getsource(HL.equity); a="v = eq * swing.lev_cap(o, p[\"atr\"]) * post_k / o"; assert a in src
exec(src.replace(a,"v = eq * min(swing.lev_cap(o, p[\"atr\"]) * post_k, SCAP) / o"),HL.__dict__)
V4={'現行':(1.,3.,3.125),'×1.25 上限3.375':(1.25,3.375,3.375),'×1.5 上限3.75':(1.5,3.75,3.75),'×1.5 上限4.5':(1.5,4.5,4.6875)}
def job4(v): k,mx,sc=V4[v]; seta(k=k,mx=mx); HL.SCAP=sc; return v,deco2(FL)
if __name__=='__main__':
    t=time.time()
    with Pool(2) as P: X=dict(P.map(job4,list(V4),chunksize=1))
    pickle.dump(X,open(CA+'_x4.pkl','wb')); print('%.0f 秒'%(time.time()-t)); f=lambda r:(cagr(r),mdd(r),sh(r))
    for v in V4:
        x=X[v]; a=f(x['rule']); b=f(x['old']); n=np.array([f(q) for q in x['nb']]); print('%-16s 2018/8～ 年化%6.1f%% 回檔%6.1f%% 夏普%.2f 最差一天%.1f%% ｜2015～2018 %5.1f%% %6.1f%% ｜81組 %6.1f %6.1f 最差5%%%6.1f'%((v,)+a+(x['rule'].min()*100,)+b[:2]+(np.median(n[:,0]),np.median(n[:,1]),np.percentile(n[:,1],5))))
    import c2; from c2 import simulate,ce
    base=X['現行']; KK={v:i for i,v in enumerate(V4)}
    c2.X={i:X[v] for v,i in KK.items()}; c2.B=base; c2.KS=[0,1,2,3]
    # c2.world 用 k 只當作字典的鍵；環境和訊號的縮放用各版本自己的資料
    for w in 'ABCD':
        D=c2.world(w,4000,1260,ks=[0,1,2,3]); r0=None
        for v,i in KK.items():
            W,dd,bd,put=simulate(D,50,lambda W,i=i:np.where(W<100,i,0)); g=[ce(W,x) for x in(1,3,5)]; r0=r0 or g
            print('  %s 50萬起、<100萬用 %-14s 5年後 一成%5.0f 中位%5.0f 九成%6.0f ｜操作≤−50%% %3.0f%% ｜餘額掉35%% %3.0f%% ｜效用 γ1%+5.1f γ3%+5.1f γ5%+5.1f'%(w,v,*np.percentile(W,[10,50,90]),100*(dd<=-.5).mean(),100*(bd<=-.35).mean(),*[100*(a/b-1) for a,b in zip(g,r0)]))
