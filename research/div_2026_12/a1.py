"""A1 分三份：真實訊號（2018/8～2026/12、2015/6～2018/8）每個天數單做、分三份、五份；含成本、含行情差 0.8；重疊、相關、降槓桿的對照。"""
import os,sys; os.environ.setdefault('OLDF','/home/user/joshua6300018/taifex_crawler/history_data')
sys.path.insert(0,'/tmp/res/research/swing_2026_12/regime')
from base import *
import pickle
def ser(seg,l):
    z=zc(OLD,l,60); o=zc(ORR,l,60) if seg=='new' else {}
    st0,e=(S0,'2026-12-24') if seg=='new' else (O0,O1); R_,tx,_=rules(start=st0,end=e,ZT=z,ZO=o,D1=DAY1 if seg=='new' else DAYL); A=account(R_,tx,cap=4e9,mult=10.,start=st0)
    pos=np.array([(x[2]*10*0+0) for x in A]); L=R_['txL'][1]; 
    return daily(A),[x[0] for x in A],len(L)+len(R_['runs']),np.array([ (1 if x[2]>0 or x[3]>0 else -1 if x[4]!=0 else .5 if x[5]>0 else 0) for x in A])
def S_(r): v=np.cumprod(1+r); return (v[-1]**(252/len(r))-1)*100,r.mean()/r.std(ddof=1)*252**.5,(v/np.maximum.accumulate(np.r_[1.,v])[1:]-1).min()*100
f3=lambda r:'年化%6.1f 夏普%.2f 回檔%6.1f'%S_(r)
if __name__=='__main__':
    D={}
    for seg in('old','new'):
        for l in range(3,9): D[seg,l]=ser(seg,l)
        X={l:D[seg,l][0] for l in range(3,9)}; print('==',seg,D[seg,5][1][0],D[seg,5][1][-1])
        for l in X: print(' 看%d天'%l,f3(X[l]),'筆',D[seg,l][2])
        T=(X[4]+X[5]+X[6])/3; print(' 三份456',f3(T)); print(' 五份3-7',f3(sum(X[l] for l in range(3,8))/5))
        k=T.std()/X[5].std(); print(' 單看5天縮到同波動 ×%.2f'%k,f3(X[5]*k)); m=[S_(X[l]) for l in(4,5,6)]; print(' 4/5/6 單做平均',np.mean(m,0).round(2)); print(' 三份放大到5天的波動 ×%.2f'%(1/k),f3(T/k))
        print(' 相關 4-5 %.2f 5-6 %.2f 4-6 %.2f'%tuple(np.corrcoef([X[4],X[5],X[6]])[[0,1,0],[1,2,2]]))
        P=np.array([D[seg,l][3] for l in(4,5,6)]); print(' 三份狀態全同 %.0f%%；一多一空 %.1f%%；兩份有台指時第三份沒有 %.0f%%'%((P.max(0)==P.min(0)).mean()*100,((P==1).any(0)&(P==-1).any(0)).mean()*100,((np.abs(P)==1).sum(0)==2).mean()*100))
        ds=D[seg,5][1]; yr={}
        for i,d in enumerate(ds): yr.setdefault(d[:4],[]).append(i)
        print(' 逐年 5天|三份|4|6',{y:'%.0f|%.0f|%.0f|%.0f'%tuple((np.prod(1+a[ix])-1)*100 for a in(X[5],T,X[4],X[6])) for y,ix in yr.items()})
    pickle.dump(D,open('/tmp/w/a1.pkl','wb'))
