"""I4 雜訊區突破（Zarattini、Aziz、Barbon 2024，標普 ETF 的日內動能；公開參數：14 天平均絕對走勢當雜訊區、每 30 分鐘看一次、停損用雜訊區邊界與 VWAP、收盤出）→ 台指日盤、台指夜盤（美股時段）。
理由：價格走出平常這個時間該有的範圍＝有大單沒做完。gap10／night 就是這件事的簡化版；如果完整版明顯比較好，就值得換。"""
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/prop')
from h1 import *
import base_short as bs
from numba import njit
@njit(cache=True)
def noise(O,H,L,C,V,st,en,ref,vm,look,step,cost,first):
    """st[d]、en[d]＝這天的起訖欄；ref＝前收；回傳每天淨報酬(%)與筆數。"""
    nd,n=C.shape; R=np.full(nd,np.nan); K=np.zeros(nd); M=np.full((nd,n),np.nan); good=np.zeros(nd,np.bool_)
    for d in range(nd):
        if np.isfinite(O[d,st[d]]) and np.isfinite(C[d,en[d]]) and np.isfinite(ref[d]):
            good[d]=True
            for j in range(st[d],en[d]+1): M[d,j-st[d]]=abs(C[d,j]/O[d,st[d]]-1)
    idx=np.flatnonzero(good)
    for q in range(look,len(idx)):
        d=idx[q]; o=O[d,st[d]]; up0=max(o,ref[d]); dn0=min(o,ref[d]); pos=0; ent=0.; pnl=0.; k=0; pv=0.; vv=0.; L_=en[d]-st[d]
        for i in range(L_+1):
            j=st[d]+i; tp=(H[d,j]+L[d,j]+C[d,j])/3; v=V[d,j]; pv+=tp*v; vv+=v
            if i==L_:
                if pos!=0: pnl+=pos*(C[d,j]/ent-1); pos=0
                break
            if (i+1)%step==0 and i+1>=first:
                s=0.; c_=0
                for b in range(1,look+1):
                    m=M[idx[q-b],i]
                    if m==m: s+=m; c_+=1
                sg=vm*s/max(c_,1); up=up0*(1+sg); dn=dn0*(1-sg); p=C[d,j]; vw=pv/vv if vv>0 else p; nx=O[d,j+1]
                if pos>0 and p<max(up,vw): pnl+=nx/ent-1; pos=0
                elif pos<0 and p>min(dn,vw): pnl+=-(nx/ent-1); pos=0
                if pos==0:
                    if p>up and p>vw: pos=1; ent=nx; k+=1; pnl-=cost
                    elif p<dn and p<vw: pos=-1; ent=nx; k+=1; pnl-=cost
        R[d]=pnl; K[d]=k
    return R,K
def rep(lab,R,K,ref_atr,sets):
    x=R/ref_atr; o_=[]
    for n,m in sets:
        g=m&np.isfinite(x); z=x[g]; o_.append('%s %d天 %.1f筆/天 %+.4f 夏普%.2f'%(n,len(z),K[g].mean(),z.mean(),z.mean()/z.std()*245**.5))
    print(lab,' ｜ '.join(o_))
an=np.arange(ND); KN=np.array([d>='2017-05-16' for d in DATES]); atr=PA/PC; okd=np.isfinite(PA)&~SYN&np.isfinite(day_o); PF=np.r_[False,FLAT[:-1]]; P5=np.r_[False,(NOPOS&~FLAT)[:-1]]
SD=(('2011-16',okd&(YR<=2016)),('17-21',okd&(YR>=2017)&(YR<=2021)),('22-26',okd&(YR>=2022)),('季線下',okd&~UP),('沒台指',okd&NOPOS),('空手',okd&FLAT)); SN=(('17-21',KN&ok&(YR<=2021)),('22-26',KN&ok&(YR>=2022)),('季線下',KN&ok&~UP),('空手晚上',KN&ok&PF),('抱0050晚上',KN&ok&P5))
print('台指日盤（參考價＝昨收 13:45），單位 ATR/天，已扣成本')
for vm in (.8,1.,1.2,1.4):
    for step in (30,60): R,K=noise(dO,dH,dL,dC,np.nan_to_num(dV),np.zeros(ND,np.int64),ENDC.astype(np.int64),PC,vm,14,step,COST,30); rep(f'  VM{vm} 每{step}分',R,K,atr,SD)
R,K=noise(dO,dH,dL,dC,np.nan_to_num(dV),np.zeros(ND,np.int64),ENDC.astype(np.int64),bs.REF,1.,14,30,COST,30); rep('  參考價＝05:00',R,K,atr,SD)
print('台指夜盤（美股開盤起算，參考價＝昨收 13:45，05:00 出）')
for vm in (.8,1.,1.2,1.4):
    for step in (30,60): R,K=noise(nO,nH,nL,nC,np.nan_to_num(nV),u.astype(np.int64),np.full(ND,839),PC,vm,14,step,COST,30); rep(f'  VM{vm} 每{step}分',R,K,atr,SN)
rg,sg,xg,_=bs.gap10(mask=okd); z=np.zeros(ND); z[rg]=xg; print('對照 gap10 ',' ｜ '.join('%s %+.4f 夏普%.2f'%(n,z[m].mean(),z[m].mean()/z[m].std()*245**.5) for n,m in SD))
import n3 as N
z=np.nan_to_num(N.pnl(N.sig(0.,.15,30,0),N.both(30,.75))); print('對照 night ',' ｜ '.join('%s %+.4f 夏普%.2f'%(n,z[m].mean(),z[m].mean()/z[m].std()*245**.5) for n,m in SN))
