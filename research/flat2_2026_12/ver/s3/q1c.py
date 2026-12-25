"""規格 1 的 c：把整個搜尋重做，算校正後的 p。
搜尋＝濾網 3（不分／同向／反向）× 晚上種類（抱 0050／空手／有台指單／全部；可再加『含週五』）× G 門檻 4 × Q 門檻 4 × 分鐘 6 × 停損 3。
檢定一：把每晚的（G、Q）整段平移到別的晚上（結果、晚上種類不動）→ 『什麼都沒有』。
檢定二：只平移 G（Q 和結果不動）→ 『夜盤動能本來就有，濾網沒有用』，看同向−反向的 t。"""
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/ver/s3')
from q1b import *
MM=[15,20,30,45,60,75]; GT=[0,.1,.2,.3]; QT=[.05,.1,.15,.2]; SS=[.5,.75,1.0]; CT=['0050','空手','台指','全部']
def load(fri=False,settle='G'):
    U=[t for t in T if t['us'] and (fri or t['gap']==1) and np.isfinite(t[settle])]
    G=np.array([t[settle] for t in U]); Q=np.array([[t['qo'][QM.index(m)] for m in MM] for t in U]); R=np.array([[[ [t['R'][EM.index(m),d,SL.index(s)] for s in SS] for d in(0,1)] for m in MM] for t in U])
    K=np.c_[[np.array([t['cat']==c for t in U]) for c in CT[:3]]+[np.ones(len(U),bool)]].T.astype(float); return U,G,Q,R,K
def grid(G,Q,R,K,minn=15):
    """回傳 n,mean,t：[濾網3, 種類, 分6, 停損3, G4, Q4]"""
    N_,nk=K.shape; out=np.full((3,3,nk,len(MM),len(SS),len(GT),len(QT)),np.nan)
    ag=abs(G)[:,None]>np.array(GT)[None]            # n×4
    for mi in range(len(MM)):
        q=Q[:,mi]; aq=abs(q)[:,None]>np.array(QT)[None]; same=(np.sign(G)*np.sign(q))
        M=np.concatenate([(np.ones((N_,4,1),bool)&aq[:,None,:]).reshape(N_,16),((ag[:,:,None]&aq[:,None,:])&(same>0)[:,None,None]).reshape(N_,16),((ag[:,:,None]&aq[:,None,:])&(same<0)[:,None,None]).reshape(N_,16)],1).astype(float)
        n=M.T@K; d=np.where(q>0,0,1)
        for si in range(len(SS)):
            r=R[np.arange(N_),mi,d,si]; s1=M.T@(K*r[:,None]); s2=M.T@(K*(r*r)[:,None]); mu=s1/np.maximum(n,1); va=(s2-n*mu*mu)/np.maximum(n-1,1); t=mu/np.sqrt(np.maximum(va,1e-9)/np.maximum(n,1)); bad=n<minn; mu[bad]=np.nan; t[bad]=np.nan
            for x,a in enumerate((n,mu,t)): out[x,:,:,mi,si]=a.reshape(3,4,4,nk).transpose(0,3,1,2)
    return out
def block(o):
    """每一塊（濾網×種類）的中位平均、中位 t、最大 t、正的比例"""
    mu,t=o[1].reshape(3,o.shape[2],-1),o[2].reshape(3,o.shape[2],-1); return np.nanmedian(mu,2),np.nanmedian(t,2),np.nanmax(t,2),np.nanmean(np.where(np.isnan(mu),np.nan,mu>0),2),np.sum(~np.isnan(mu),2),np.nanmin(mu,2)
def dstat(o):
    """同向−反向：每一格的 t（中位）"""
    n,mu,t=o[0],o[1],o[2]; se2=(mu/t)**2; d=mu[1]-mu[2]; q=d/np.sqrt(se2[1]+se2[2]); return np.nanmedian(d.reshape(d.shape[0],-1),1),np.nanmedian(q.reshape(q.shape[0],-1),1)
if __name__=='__main__':
    settle=sys.argv[1] if len(sys.argv)>1 else 'G'; U,G,Q,R,K=load(settle=settle); print('晚上數',len(U),'結算日用','次月收盤' if settle=='G' else '調整後近月','各種類',K.sum(0))
    o=grid(G,Q,R,K); b=block(o); FN=['不分','同向','反向']
    for f in range(3):
        for c in range(4): print(f'{FN[f]} {CT[c]:5s} 組數 {b[4][f,c]:3d} 中位平均 {b[0][f,c]:+.3f} 中位 t {b[1][f,c]:5.2f} 最大 t {b[2][f,c]:5.2f} 正的 {b[3][f,c]*100:3.0f}% 最差 {b[5][f,c]:+.3f}')
    dm,dt_=dstat(o); print('同向−反向 中位差',dict(zip(CT,np.round(dm,3))),'中位 t',dict(zip(CT,np.round(dt_,2))))
    rng=np.random.default_rng(5); n=len(U); NP=1000; sh=rng.integers(20,n-20,NP); A1=np.zeros((NP,3,4)); A2_=np.zeros((NP,3,4)); D2=np.zeros((NP,4)); D2m=np.zeros((NP,4)); B2=np.zeros((NP,3,4))
    import warnings; warnings.simplefilter('ignore')
    for i,s in enumerate(sh):
        bb=block(grid(np.roll(G,s),np.roll(Q,s,0),R,K)); A1[i],A2_[i]=bb[1],bb[2]
    print('\n檢定一（什麼都沒有）：'); x=b[1][1,0]; y=b[2][1,0]
    print(f'  抱 0050 同向 中位 t {x:.2f}：只看這一塊 p {np.mean(A1[:,1,0]>=x):.3f}；12 塊取最大 p {np.mean(np.nanmax(A1.reshape(NP,-1),1)>=x):.3f}；只有 0050 的 3 種濾網取最大 p {np.mean(np.nanmax(A1[:,:,0],1)>=x):.3f}')
    print(f'  最好那一格 t {y:.2f}：這一塊裡取最大 p {np.mean(A2_[:,1,0]>=y):.3f}；12 塊全部取最大 p {np.mean(np.nanmax(A2_.reshape(NP,-1),1)>=y):.3f}')
    x0=o[2][1,0,MM.index(30),SS.index(.75),0,QT.index(.15)]; print(f'  規格那一格 t {x0:.2f}：整個搜尋取最大 p {np.mean(np.nanmax(A2_.reshape(NP,-1),1)>=x0):.3f}')
    for f in range(3): print('   ',FN[f],'各種類單塊 p',{c:round(float(np.mean(A1[:,f,j]>=b[1][f,j])),3) for j,c in enumerate(CT)})
    for i,s in enumerate(sh):
        oo=grid(np.roll(G,s),Q,R,K); D2m[i],D2[i]=dstat(oo); B2[i]=block(oo)[1]
    print('檢定二（夜盤動能本來就有、同向濾網沒用）：'); 
    for j,c in enumerate(CT): print(f'  {c}：同向−反向 中位差 {dm[j]:+.3f}、中位 t {dt_[j]:.2f}，單看 p(單邊) {np.mean(D2[:,j]>=dt_[j]):.3f}')
    k=[0,1,2]; print(f'  三種晚上 × 兩種方向（同向好、反向好都算）取最大：p {np.mean(np.max(abs(D2[:,k]),1)>=dt_[0]):.3f}；同向 0050 的中位 t {x:.2f} 在三種濾網裡取最大 p {np.mean(np.nanmax(B2[:,:,0],1)>=x):.3f}')
