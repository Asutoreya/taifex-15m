"""C1 最後的組合比較＋換一批亂數重做（2001～2120 的種子）。"""
from b3 import *
def tab(Ws,dx,lab):
    x=tow(F3['公債'],dx); x=x-.25*x.mean()                     # 三腳打 75 折
    for nm,g in(('5天',lambda w:w[2]),('5天×0.85',lambda w:.85*w[2]),('三份',lambda w:w[1:4].mean(0)),('5天＋三腳5%',lambda w:w[2]+.5*x),('5天＋三腳10%',lambda w:w[2]+x),('5天×0.85＋三腳10%',lambda w:.85*w[2]+x),('三份＋三腳10%',lambda w:w[1:4].mean(0)+x)):
        q=np.array([[*S_(g(w)),hit(g(w),-.25),hit(g(w),-.35)] for w in Ws]); print(lab,nm.ljust(12,'　'),'年化%.0f 夏普%.2f 回檔%.0f 25%%:%.0f 35%%:%.0f'%(*np.median(q[:,:3],0),*q[:,3:].mean(0)))
for k,nm,dx in(('alive','真實',dn),('half','一半有效',dn),('dead','沒用',dd_)): tab([w for a,w in W if a==k],dx,nm)
import a2
def j2(a): return a2.job(a)
if __name__=='__main__':
    with Pool(4) as P: R2=P.map(j2,[('half',i) for i in range(2001,2061)]+[('dead',i) for i in range(2001,2061)],chunksize=3)
    for k,nm,dx in(('half','換亂數 一半有效',dn),('dead','換亂數 沒用',dd_)): tab([w for a,w in R2 if a==k],dx,nm)
