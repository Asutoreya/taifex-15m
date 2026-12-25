import sys,warnings; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/ver/s3'); warnings.simplefilter('ignore')
from q1c import *
for se in('G','Gadj'):
    U,G,Q,R,K=load(settle=se); n=len(U); o=grid(G,Q,R,K); md=lambda o:np.nanmedian(o[1].reshape(3,o.shape[2],-1),2); real=md(o); j,s,g0,q0=MM.index(30),SS.index(.75),0,QT.index(.15); cell=o[1][:,:,j,s,g0,q0]; rng=np.random.default_rng(31); B=[];C_=[]
    for sh in rng.integers(20,n-20,1500): x=grid(np.roll(G,sh),Q,R,K); B.append(md(x)); C_.append(x[1][:,:,j,s,g0,q0])
    B,C_=np.array(B),np.array(C_); mb,mc=np.max(B[:,1:,0],1),np.max(C_[:,1:,0],1)
    print('結算日用','次月收盤（規格文字）' if se=='G' else '調整後近月（他的程式）',f'｜規格那一格 {cell[1,0]:+.3f}：亂丟濾網挑較好那邊 平均 {mc.mean():+.3f}、≥ 的機率 {np.mean(mc>=cell[1,0]):.2f}｜整片中位 {real[1,0]:+.3f}：亂丟平均 {mb.mean():+.3f}、≥ 的機率 {np.mean(mb>=real[1,0]):.2f}')
