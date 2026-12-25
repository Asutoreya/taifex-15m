"""停用線 −5 ATR：有優勢／沒優勢時多久會碰到、碰到時帳戶賠多少（1 口微台、40 萬、現在的 ATR 3.7%）。逐筆重抽。"""
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/w')
from sz0 import *
from numba import njit,prange
@njit(parallel=True,cache=True)
def kill(x,n,T,line,sticky,seed):
    out=np.empty((n,3)); N=len(x)
    for p in prange(n):
        np.random.seed(seed+p); c=0.;pk=0.;hit=-1.;atc=0.
        for t in range(T):
            c+=x[np.random.randint(N)]; pk=max(pk,c)
            if c-pk<=-line and hit<0: hit=t+1; atc=c
        out[p,0]=hit; out[p,1]=atc; out[p,2]=c
    return out
yrs=11.5
for nm,f,m in(('跳空單（沒台指部位）',gap10,NOPOS),('夜盤單（完全空手）',night,NF)):
    for sl in(.75,.5):
        r,s,x,_=f(mask=m,sl=sl); x=np.asarray(x,float); py=len(x)/yrs if f is gap10 else len(x)/9.6
        print('%s 停損 %.2f：%d 筆、每年 %.0f 筆、平均 %+.3f、標準差 %.2f、最差 %.2f'%(nm,sl,len(x),py,x.mean(),x.std(),x.min()))
        for lab,h in(('優勢照回測',0),('優勢剩一半',.5),('沒有優勢',1.)):
            y=x-h*x.mean()
            for line in(5.,3.):
                a=[]
                for Y in(1,2,5):
                    k=kill(y,20000,max(1,int(round(py*Y))),line,True,11); a.append('%d 年內碰到 %4.1f%%'%(Y,(k[:,0]>0).mean()*100))
                print('   ',lab,'停用線 -%g ATR：'%line,'、'.join(a))
A=1416.; print('40 萬、1 口：1 ATR＝%.2f%% 本金；-5 ATR＝-%.1f%%、-3 ATR＝-%.1f%%'%(A*10/4e5*100,5*A*10/4e5*100,3*A*10/4e5*100))
