"""C2 只做黃金＋美元兩腳（合計波動同樣 10%）和三腳比；現在各資金要幾口。"""
from b3 import *
D2=(LG['金']+LG['美元'])*1.5**.5; V={'兩腳':D2,'三腳公債':F3['公債'],'三腳殖利率':F3['殖利率']}
for n,s in V.items(): print(n,'2000～',G.f(s['2000':]),'1987～99',G.f(s['1987':'1999']) if n!='兩腳' else '', '2015～',G.f(s['2015':]))
r=D['new',5][0]; ds=D['new',5][1]
for n,s in V.items():
    x=tow(s,ds); print('真實',n,'5%',f3(r+.5*x),'10%',f3(r+x)); x=tow(s,dn); x=x-.25*x.mean()
    for k in('half','q1','dead'):
        x=tow(s,dd_ if k=='dead' else dn); x=x-.25*x.mean(); q=[np.array([[*S_(w[2]+a*x),hit(w[2]+a*x,-.25),hit(w[2]+a*x,-.35)] for kk,w in W if kk==k]) for a in(0,.5,1.)]; print('  ',k,' | '.join('%.0f/%.2f/%.0f/%.0f/%.0f'%(*np.median(z[:,:3],0),*z[:,3:].mean(0)) for z in q))
pl={'金':661748,'美元':429178,'債':462462}; mg={'金':22000,'美元':6908,'債':10907}
for C in(1e6,2e6,3e6,5e6):
    for tv in(.05,.1): L={k:int(C*tv/.1/v+.5) for k,v in pl.items()}; L2={k:C*tv/.1*1.2247/pl[k] for k in('金','美元')}; print(int(C/1e4),tv,'三腳',L,'保證金',sum(L[k]*mg[k] for k in L),'兩腳',{k:(round(v,1),int(v+.5)) for k,v in L2.items()},'保證金',sum(int(v+.5)*mg[k] for k,v in L2.items()))
