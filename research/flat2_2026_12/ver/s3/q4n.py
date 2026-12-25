"""規格 1 的 d（後半）：整個帳戶。每一組參數自己判斷哪些晚上抱 0050／空手；短單整數口（標準倍數用 100 萬、1.5 倍用 40 萬）、停損一次 2%。
優勢 h：每一招把損益減掉 (1−h)×該招平均。大跳空：一年 0.6 次，中的那天整個曝險（台指多單＋0050＋做多的夜盤單）一起跳 −6%～−10%。"""
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/ver/s1'); sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/ver/s2')
from q4 import *
T3,QM,EM,SL=pickle.load(open(S_+'ver/s3/tab.pkl','rb')); PX=38300.
def newt(kind='same',qm=30,qt=.15):
    o=[]; j=EM.index(qm)
    for t in T3:
        if not t['us'] or t['gap']!=1: continue
        q=(t['E'][j]-t['p0'])/t['A']; g=t['G']
        if not abs(q)>qt or not np.isfinite(g): continue
        if kind=='same' and not g*q>0: continue
        d=0 if q>0 else 1; o.append(dict(kind='5',d=t['ev'],nd=t['d'],s=1 if q>0 else -1,r=t['R'][j,d,SL.index(.75)],rS=t['R'][j,d,SL.index(.5)],v=t['v']))
    return o
NEW=newt(); NEWALL=newt('all'); SD={(t['kind'],t['d']):t['s'] for t in BB}
def pnl(T,ds,cap,h,X=.02):
    """(每日損益, 每日夜盤做多的槓桿)"""
    x=np.zeros(len(ds)); lv=np.zeros(len(ds)); ix={d:i for i,d in enumerate(ds)}; Q=[]
    for t in T:
        d=t['d'] if t['kind']=='g' else t['nd']
        if d not in ix: continue
        A=PX*t['v']; q=np.floor(cap*X/(7.5*A)+1e-9); r=t['r']
        if q<1: q=np.floor(cap*X/(5*A)+1e-9); r=t['rS']
        if q>=1:
            Q.append((ix[d],q*10*A*r/cap,q*10*A/cap,t['kind']))
            if t['kind']!='g' and t['s']>0: lv[ix[d]]+=q*10*PX/cap
    M={}
    for _,p_,k_,b_ in Q: m=M.setdefault(b_,[0.,0.]); m[0]+=p_; m[1]+=k_
    for i,p_,k_,b_ in Q: x[i]+=p_-(1-h)*k_*M[b_][0]/M[b_][1]
    return x,lv
def one5(a):
    p,small=a; kw={}
    if p is not None: z_,o_=zz(p); kw=dict(ZT=z_,ZO=o_)
    R_,tx,_=rules(start=S0,end=S1,small=small,**kw); A=A2(R_,tx,S0); r=daily(A); C={b['d']:b['c'] for b in tx}; ds=[x[0] for x in A]
    lev=np.array([max(0.,x[2]*10*C[x[0]]/(x[1]*4e9)) for x in A]); w=np.array([x[5] for x in A])
    # 曝險要看前一天收盤抱著什麼（跳空發生在隔夜）
    lev=np.r_[0,lev[:-1]]; w=np.r_[0,w[:-1]]
    busy,nite,ent,w5=pos_days(R_,tx,S0); g=[t for t in BB if t['kind']=='g' and t['d']>=S0 and t['d'] not in busy]; n=[t for t in BB if t['kind']=='n' and t['d']>=S0 and t['d'] not in nite and t['nd'] not in ent and not w5.get(t['nd'],0.)]
    f=lambda L:[t for t in L if t['d']>=S0 and t['d'] not in nite and t['nd'] not in ent and w5.get(t['nd'],0.) and w5.get(t['d'],0.)]
    return r,lev,w,ds,g+n,f(NEW),f(NEWALL)
def mc5(sets,rng,n=30000,yrs=5,blk=20,lam=0.):
    T_=252*yrs; K=len(sets[0][2])+1; hit=np.zeros(K); term=[[] for _ in range(K)]; md=[[] for _ in range(K)]
    for _ in range(n//500):
        E0,r0,sh_=sets[rng.integers(len(sets))]; m=len(r0); s=rng.integers(0,m-blk,(500,T_//blk+1)); idx=(s[:,:,None]+np.arange(blk)).reshape(500,-1)[:,:T_]; ev=(rng.random(idx.shape)<lam/252) if lam else None; g=GAP[rng.integers(0,5,idx.shape)] if lam else None
        for k in range(K):
            x=r0[idx] if k==0 else r0[idx]+sh_[k-1][0][idx]
            if lam: E=E0[idx] if k==0 else E0[idx]+sh_[k-1][1][idx]; x=np.where(ev&(E>0),E*g,x)
            v=np.cumprod(1+np.maximum(-.99,x),1); d=v/np.maximum.accumulate(np.c_[np.ones(500),v],1)[:,1:]-1; mn=d.min(1); hit[k]+=(mn<=-.35).sum(); term[k]+=list(v[:,-1]**(1/yrs)-1); md[k]+=list(mn)
    return [(hit[k]/n*100,np.median(term[k])*100,np.median(md[k])*100,np.percentile(md[k],5)*100) for k in range(K)]
s3=lambda r:((np.prod(1+r)**(252/len(r))-1)*100,r.mean()/r.std()*252**.5,mdd(r)*(1 if abs(mdd(r))>1 else 100))
if __name__=='__main__':
    kind=sys.argv[1]
    for small,cap,nm in((False,1e6,'標準倍數（短單用 100 萬算口數）'),(True,4e5,'小帳戶 1.5 倍（短單用 40 萬算口數）')):
        job=[(None,small)] if kind=='cur' else [(p,small) for p in NB]
        if len(job)>1:
            with Pool(2) as P: X=P.map(one5,job,chunksize=6)
        else: X=[one5(job[0])]
        yr=len(X[0][3])/252; print('\n==',nm,'現行參數' if kind=='cur' else '81 組鄰近','每年：現有短單 %.1f 筆、新單（同向）%.1f 筆、不加條件 %.1f 筆'%tuple(np.mean([len(x[i]) for x in X])/yr for i in(4,5,6)))
        VR=[(h,v) for h in(1.,.5,0.) for v in('舊','新')]; sets=[]
        for x in X:
            o=[]
            for h,v in VR: a=pnl(x[4],x[3],cap,h); b=pnl(x[5],x[3],cap,h) if v=='新' else (0.,0.); o.append((a[0]+b[0],a[1]+b[1]))
            sets.append((x[1]+x[2],x[0],o))
        if kind=='cur':
            x=X[0]; r=x[0]; print('  歷史 2018/8～2026/12：沒有短單 年化 %.1f%% 夏普 %.2f 回檔 %.1f%%'%s3(r))
            for (h,v),q in zip(VR,sets[0][2]): print(f'     優勢剩 {h*100:3.0f}%% {v}：年化 %.1f%% 夏普 %.2f 回檔 %.1f%%'%s3(r+q[0]))
            q=pnl(x[6],x[3],cap,1.)[0]; a=pnl(x[4],x[3],cap,1.)[0]; print('     （不加同向條件：年化 %.1f%% 夏普 %.2f 回檔 %.1f%%）'%s3(r+a+q)); b=pnl(x[5],x[3],cap,1.)[0]; print('     新單自己一年 %.2f%%、最大一天賠 %.2f%%、筆數 %d'%(b.sum()/yr*100,b.min()*100,(b!=0).sum()))
        for lam,ln in((0,'照歷史'),(5/8.4,'加上大跳空')):
            o=mc5(sets,np.random.default_rng(21),lam=lam); print(f'  {ln}：沒有短單 碰 −35% {o[0][0]:.1f}%、年化中位 {o[0][1]:.0f}%、回檔中位 {o[0][2]:.1f}%')
            for (h,v),q in zip(VR,o[1:]): print(f'     優勢剩 {h*100:3.0f}% {"現有兩招" if v=="舊" else "加規格 1 "}：碰 −35% {q[0]:.1f}%、年化中位 {q[1]:.1f}%、回檔中位 {q[2]:.1f}%、最差 5% {q[3]:.1f}%')
