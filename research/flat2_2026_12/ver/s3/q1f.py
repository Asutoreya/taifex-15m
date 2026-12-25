"""『每種晚上各挑最好的濾網』本身會灌水多少：把 G 平移到別的晚上（濾網變成亂丟），再照同樣方法挑，看挑出來的比不分多多少。
另外：不加條件的版本（現有夜盤單直接用在抱 0050 的晚上）的各種檢查；提案人定義下的延後；40 萬的口數。"""
import sys,warnings; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/ver/s3'); warnings.simplefilter('ignore')
from q1c import *
U,G,Q,R,K=load(); n=len(U); o=grid(G,Q,R,K); mm=lambda o:np.nanmedian(o[1].reshape(3,o.shape[2],-1),2); real=mm(o); j,s,g0,q0=MM.index(30),SS.index(.75),0,QT.index(.15); cell=o[1][:,:,j,s,g0,q0]
rng=np.random.default_rng(12); B=[];C_=[];BC=[]
for sh in rng.integers(20,n-20,800):
    x=grid(np.roll(G,sh),Q,R,K); B.append(mm(x)); C_.append(x[1][:,:,j,s,g0,q0]); BC.append(np.nanmax(x[1][1:,0].reshape(2,-1),1))
B=np.array(B); C_=np.array(C_)
print('抱 0050：不分 整片中位',round(real[0,0],3),'同向',round(real[1,0],3),'｜濾網亂丟時，挑同向／反向較好的那個：整片中位平均',round(np.max(B[:,1:,0],1).mean(),3),'→ 灌水',round(np.max(B[:,1:,0],1).mean()-real[0,0],3),'；標準差',round(B[:,1,0].std(),3))
print('  規格那一格：不分',round(cell[0,0],3),'同向',round(cell[1,0],3),'；亂丟時挑較好的平均',round(np.max(C_[:,1:,0],1).mean(),3),'灌水',round(np.max(C_[:,1:,0],1).mean()-cell[0,0],3),'；亂丟時同向≥',round(cell[1,0],3),'的機率',round(np.mean(np.max(C_[:,1:,0],1)>=cell[1,0]),2))
print('空手：不分',round(real[0,1],3),'反向',round(real[2,1],3),'亂丟挑較好的',round(np.max(B[:,1:,1],1).mean(),3))
# 不加條件
f=lambda c,yr=lambda y:True,sl=.75,cost=1,em=30:[t['R'][EM.index(em),0 if t['qo'][QM.index(30)]>0 else 1,SL.index(sl)]-(cost-1)*COST*t['E'][EM.index(em)]/t['A'] for t in T if t['us'] and t['gap']==1 and t['cat']==c and abs(t['qo'][QM.index(30)])>.15 and yr(t['y'])]
x=f('0050'); print('不加條件（抱 0050）',st(x)); print('  前',st(f('0050',lambda y:y<=2021)),'後',st(f('0050',lambda y:y>=2022))); print('  拿掉最好 5 筆',st(np.sort(x)[:-5]),'成本加倍',st(f('0050',cost=2)),'停損 .5',st(f('0050',sl=.5))); print('  延後',{m-30:round(np.mean(f('0050',em=m)),3) for m in(31,33,35,40,45)})
yy=[t['y'] for t in T if t['us'] and t['gap']==1 and t['cat']=='0050' and abs(t['qo'][QM.index(30)])>.15]; print('  逐年',{y:(round(sum(a for a,b in zip(x,yy) if b==y),1),yy.count(y)) for y in sorted(set(yy))})
# 提案人的定義（結算日用調整後近月）
P=[t for t in T if t['us'] and t['gap']==1 and t['cat']=='0050' and abs(t['qo'][QM.index(30)])>.15 and t['Gadj']*t['qo'][QM.index(30)]>0]
print('提案人定義 筆數',len(P),'延後',{m-30:round(np.mean([t['R'][EM.index(m),0 if t['qo'][QM.index(30)]>0 else 1,SL.index(.75)] for t in P]),3) for m in(30,31,33,35,40,45)})
v=np.array([t['v'] for t in P]); A=38000*v; q=np.floor(8000/(7.5*A)+1e-9); q5=np.floor(8000/(5*A)+1e-9); r=np.array([t['R'][EM.index(30),0 if t['qo'][QM.index(30)]>0 else 1] for t in P]); lots=np.where(q>=1,q,q5); pn=np.where(q>=1,q*10*A*r[:,1],q5*10*A*r[:,0]); print('40 萬：買得起',(lots>=1).sum(),'縮停損',((q<1)&(q5>=1)).sum(),'平均口數',round(lots.mean(),2),'每年',round(pn.sum()/9.6),'元、一筆最多賠',round(pn.min()))
