from b1 import *
import pickle
if __name__=='__main__':
    R_=pickle.load(open('/tmp/w/b1.pkl','rb')); s=Seg('new'); so=Seg('old'); z,zo=s.arr(ZT),s.arr(ZO); zp=so.arr(zold(P0)); nn=np.full(so.n,np.nan)
    f=lambda x:f'{x[0]:.1f}%/{x[1]:.2f}/{x[2]:.1f}｜前{x[3]:.0f}%/{x[4]:.2f} 後{x[5]:.0f}%/{x[6]:.2f}｜{x[7]:.0f}筆'
    # 現行規則自己的鄰近 81 組
    for raw in(False,True):
        B=bline(s,z,zo,raw); Bo=bline(so,zp,nn,raw); Bf=bline(s,z,nn_:=np.full(s.n,np.nan),raw)
        A=[];Ao=[]
        for p in NB: q=zz(p); A.append(bline(s,s.arr(q[0]),s.arr(q[1]),raw)); Ao.append(bline(so,so.arr(zold(p)),nn,raw))
        A,Ao=np.array(A),np.array(Ao)
        print('=====','只留訊號＋停損（拿掉美股、VIX、200 日線濾網、補倉）' if raw else '完整規則'); print('現行',f(B)); print('現行只用期貨',f(Bf)); print('現行 舊段',f(Bo)); print(f'現行鄰近81組：中位 年化{np.median(A[:,0]):.1f} 夏普{np.median(A[:,1]):.2f} 回檔{np.median(A[:,2]):.1f}；舊段 {np.median(Ao[:,0]):.1f}/{np.median(Ao[:,1]):.2f}/{np.median(Ao[:,2]):.1f}')
        old={k:o for j,(K,O) in R_.items() if j[0]=='old' and j[2]==raw for k,o in zip(K,O)}
        for sr in SRC:
            K=[];O=[]
            for N in NS: k,o=R_[('new',sr,raw,N)]; K+=k; O.append(o)
            O=np.concatenate(O); ok=O[:,7]>=20; win=(O[:,1]>B[1])&(O[:,0]>B[0]); both=win&(O[:,4]>B[4])&(O[:,6]>B[6])
            print(f'--- {sr}：{len(O)} 種；夏普、年化都贏現行 {win.mean():.2%}；再加前後兩段夏普都贏 {both.mean():.2%}；中位 {np.median(O[ok,0]):.1f}%/{np.median(O[ok,1]):.2f}/{np.median(O[ok,2]):.1f}')
            pl=[i for i,k in enumerate(K) if k[4]==0 and k[5]=='無' and k[6]==(2.,3.)]
            print('   只看沒加條件、停損照現行：各 N 的夏普（出場照單日 z≤−1.5／出場也用總和），進場平均每天 a＝',AS)
            for N in NS:
                g=lambda sel:' '.join('%.2f'%np.median([O[i,1] for i in pl if K[i][1]==N and K[i][2]==a and sel(K[i][3])]) for a in AS)
                print(f'    N={N:2d} 單日出場 {g(lambda b:b is None)}｜總和出場(b 0.75～1.5 中位) {g(lambda b:b is not None and .75<=b<=1.5)}')
            key=lambda i:min(O[i,4]-B[4],O[i,6]-B[6]); T=sorted(np.flatnonzero(ok),key=lambda i:-O[i,1])[:6]
            for i in T: 
                k=K[i]; o2=old.get(('只用期貨',)+k[1:]); print('   夏普最好',k[1:],f(O[i]),'｜舊段(只用期貨同寫法)',f'{o2[0]:.1f}/{o2[1]:.2f}')
