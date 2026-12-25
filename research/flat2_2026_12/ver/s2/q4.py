"""問題 4：疊到整個帳戶。5 年內從高點掉 35% 的機率（20 天一塊重抽，現行／新規則用同一組亂數比）。
短單照每一組參數自己的空手日重新判斷能不能做；優勢 100%、50%、0% ＝把每筆 r 減掉該組（招式×波動高低）平均的 0、一半、全部。"""
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/ver/s1'); sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/ver/s2')
from mc35 import *
import pickle
BB=pickle.load(open(S_+'ver/s2/base.pkl','rb')); PX=38300.
def pos_days(R_,tx,start):
    """每天：開盤執行完後有沒有台指部位（busy）、收盤後那段夜盤有沒有部位（night）、明早要不要進場、0050 權重。"""
    L=[(t['entryDate'],t['exitDate'] or '9999',t['why'] or '') for t in R_['txL'][1]+([dict(R_['txL'][0],exitDate=None,why='')] if R_['txL'][0] else [])+R_['txS'][1]+([dict(R_['txS'][0],exitDate=None,why='')] if R_['txS'][0] else [])]+[(r['entryDate'],r['exitDate'] or '9999',r['why'] or '') for r in R_['runs']]
    ds=[b['d'] for b in tx]; busy=set(); nite=set(); ent={a for a,_,_ in L}
    for a,x,w in L:
        i=bisect.bisect_left(ds,a)
        while i<len(ds) and ds[i]<=x:
            d=ds[i]
            if d<x or '停損' in w: busy.add(d)
            if d<x: nite.add(d)
            i+=1
    S.LIVE_START=start; w5=dict(S.sleeve_path(ES,R_['longs'],tx)); return busy,nite,ent,w5
def shorts_of(R_,tx,start):
    busy,nite,ent,w5=pos_days(R_,tx,start); g=[t for t in BB if t['kind']=='g' and t['d']>=start and t['d'] not in busy]; n=[t for t in BB if t['kind']=='n' and t['d']>=start and t['d'] not in nite and t['nd'] not in ent and not w5.get(t['nd'],0.)]
    return g,n
def pct(T,ds,cap,rule,h,HM=None):
    """每日短單損益（本金比例）。rule：'cur'＝2%、'new'＝3%/1.5%、數字＝固定。h＝保留幾成優勢：
    每一組（招式×波動高低）把損益減掉（1−h）×該組平均（按風險加權），所以 h＝0 時每一組加起來剛好是 0。"""
    x=np.zeros(len(ds)); ix={d:i for i,d in enumerate(ds)}; Q=[]
    for t in T:
        d=t['d'] if t['kind']=='g' else t['nd']
        if d not in ix: continue
        X=.02 if rule=='cur' else (.03 if t['v']>=.015 else .015) if rule=='new' else rule; A=PX*t['v']; q=np.floor(cap*X/(7.5*A)+1e-9); r=t['r']
        if q<1: q=np.floor(cap*X/(5*A)+1e-9); r=t['rS']
        if q>=1: Q.append((ix[d],q*10*A*r/cap,q*10*A/cap,(t['kind'],t['v']>=.015)))
    M={}
    for _,p_,k_,b_ in Q: m=M.setdefault(b_,[0.,0.]); m[0]+=p_; m[1]+=k_
    for i,p_,k_,b_ in Q: x[i]+=p_-(1-h)*k_*M[b_][0]/M[b_][1]
    return x
def one4(a):
    p,small,fake=a; kw={}
    if fake is not None: kw=dict(ZT=shiftz(ZT,DSX,fake),ZO=shiftz(ZO,DSX,fake))
    elif p is not None: z_,o_=zz(p); kw=dict(ZT=z_,ZO=o_)
    R_,tx,_=rules(start=S0,end=S1,small=small,**kw); A=A2(R_,tx,S0); r=daily(A); C={b['d']:b['c'] for b in tx}; ds=[x[0] for x in A]
    lev=np.array([max(0.,x[2]*10*C[x[0]]/(x[1]*4e9)) for x in A]); g,n=shorts_of(R_,tx,S0); return r,lev,ds,g+n
DSX=[d for d in sorted(set(ZT)|set(ZO)) if d>='2018-07-01']
def mc4(sets,rng,n=30000,yrs=5,blk=20,lam=0.):
    """sets：list of (lev, r0, [短單陣列…])。回傳每個版本（第一個＝沒有短單）的 (碰 −35%、年化中位、最大回檔中位、最差 5%)。"""
    T_=252*yrs; K=len(sets[0][2])+1; hit=np.zeros(K); term=[[] for _ in range(K)]; md=[[] for _ in range(K)]
    for _ in range(n//500):
        lev,r0,sh_=sets[rng.integers(len(sets))]; m=len(r0); s=rng.integers(0,m-blk,(500,T_//blk+1)); idx=(s[:,:,None]+np.arange(blk)).reshape(500,-1)[:,:T_]; base=r0[idx].copy()
        if lam: L=lev[idx]; ev=(rng.random(base.shape)<lam/252)&(L>0); g=GAP[rng.integers(0,5,base.shape)]; base=np.where(ev,np.maximum(-.99,L*g),base)
        for k in range(K):
            x=base if k==0 else np.maximum(-.99,base+sh_[k-1][idx]); v=np.cumprod(1+x,1); d=v/np.maximum.accumulate(np.c_[np.ones(500),v],1)[:,1:]-1; mn=d.min(1); hit[k]+=(mn<=-.35).sum(); term[k]+=list(v[:,-1]**(1/yrs)-1); md[k]+=list(mn)
    return [(hit[k]/n*100,np.median(term[k])*100,np.median(md[k])*100,np.percentile(md[k],5)*100) for k in range(K)]
def main(kind):
    ks=[int(x) for x in np.linspace(40,len(DSX)-40,60)]
    for small,cap,nm in((False,1e6,'標準倍數（短單用 100 萬算口數）'),(True,4e5,'小帳戶 1.5 倍（短單用 40 萬算口數）')):
        job={'cur':[(None,small,None)],'nb':[(p,small,None) for p in NB],'dead':[(None,small,k) for k in ks]}[kind]
        if len(job)>1:
            with Pool(2) as P: X=P.map(one4,job,chunksize=6)
        else: X=[one4(job[0])]
        print('\n==',nm,{'cur':'現行參數','nb':'81 組鄰近','dead':'外資訊號沒用（60 種錯開日期）'}[kind],'每年短單',round(np.mean([len(x[3]) for x in X])/8.4,1),'筆')
        VR=[(r_,h) for h in(1.,.5,0.) for r_ in('cur','new')]
        sets=[(x[1],x[0],[pct(x[3],x[2],cap,r_,h) for r_,h in VR]) for x in X]
        for lam,ln in((0,'照歷史'),(5/8.4,'加上大跳空')):
            o=mc4(sets,np.random.default_rng(21),lam=lam); print(f'  {ln}：沒有短單 碰 −35% {o[0][0]:.1f}%、年化中位 {o[0][1]:.0f}%、回檔中位 {o[0][2]:.1f}%')
            for (r_,h),q in zip(VR,o[1:]): print(f'     優勢剩 {h*100:3.0f}% {"現行 2%" if r_=="cur" else "新規則 "}：碰 −35% {q[0]:.1f}%、年化中位 {q[1]:.1f}%、回檔中位 {q[2]:.1f}%、最差 5% {q[3]:.1f}%')
if __name__=='__main__': main(sys.argv[1])
