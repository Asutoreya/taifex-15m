"""B4：總和的出場為什麼差。進場照現行，只換出場；看單筆出場晚幾天、多賠多少。"""
from b1 import *
s=Seg('new'); z,zo=s.arr(ZT),s.arr(ZO); e0,x0=s.base(z,zo); so=Seg('old'); zp=so.arr(zold(P0)); eo,xo=so.base(zp,np.full(so.n,np.nan))
print('現行',s.run(e0,x0).round(2)); print('進場照現行、出場只看總和 ≤ −b×N：夏普（年化/回檔）；舊段夏普')
BB=(0.,.3,.5,.75,1.,1.25,1.5)
for N in(1,2,3,4,5,6,8,10,15,20):
    S_=np.nan_to_num(zroll(z,N)/N,nan=9.); T_=np.nan_to_num(zroll(zp,N)/N,nan=9.); o=[]
    for b in BB: x=S_<=-b; q=s.run(e0&~x,x); y=T_<=-b; r=so.run(eo&~y,y); o.append(f'{q[1]:.2f}({q[0]:.0f}/{q[2]:.0f})舊{r[1]:.2f}')
    print(f' N={N:2d}',' | '.join(f'b={b}:{v}' for b,v in zip(BB,o)))
print('出場當天 z≤−1.5 之後，總和要等幾天才跌破同樣平均（−1.5、−1.0）：')
I=[i for i in np.flatnonzero(x0) if not x0[i-1]]
for N in(2,3,5,8):
    S_=zroll(z,N)/N
    for th in(1.,1.5):
        w=[next((k for k in range(0,21) if i+k<s.n and S_[i+k]<=-th),None) for i in I]; ok=[v for v in w if v is not None]; print(f'  N={N} ≤−{th}: 20 天內會跟上 {len(ok)/len(w):.0%}，跟上的平均晚 {np.mean(ok):.1f} 天')
f=lambda k:np.nanmean([(s.o[i+1+k]/s.o[i+1]-1)*100 for i in I if i+1+k<s.n]); print('z 第一天 ≤−1.5 之後台指平均：',{k:round(f(k),2) for k in(1,2,3,5,10,20)},'次數',len(I))
