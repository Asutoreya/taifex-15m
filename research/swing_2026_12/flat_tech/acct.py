"""把空手時的技術面單疊到規則帳戶上：報酬、最大回檔、夏普怎麼變。"""
from comb import *
IDX={d:i for i,d in enumerate(DATES)}
def mtm(R,lev,cost=COST,hair=0.):
    """每筆在各交易日收盤結算的報酬（佔淨值）。lev：每筆的槓桿（名目 ÷ 淨值）。hair：每筆再扣幾個 ATR（保守打折用）"""
    o=np.zeros(ND)
    for k,r in enumerate(R):
        i,j,s,e,x=int(r[0]),int(r[1]),r[2],r[3],r[4]; d0,d1=DAY[i],DAY[j]; p=e; a=A[d0]/e
        for d in range(d0,d1+1):
            if d==d1: q=x
            elif D1[d]>=0 and D1[d]>=i: q=C[D1[d]]
            else: continue
            o[d]+=lev[k]*s*(q-p)/e; p=q
        o[d1]-=lev[k]*(cost+hair*a)
    return o
def levs(R,risk=None,fix=None,cap=2.5):
    if fix: return np.full(len(R),float(fix))
    return np.minimum(cap,risk/R[:,7])                                   # R[:,7]＝停損距離 ÷ 進價
def stats(r,ds):
    v=np.cumprod(1+r); n=len(r)/245.; mdd=(v/np.maximum.accumulate(np.r_[1.,v])[1:]-1).min(); yy=np.array([d[:4] for d in ds]); ys={y:np.prod(1+r[yy==y])-1 for y in np.unique(yy)}; w=min(ys.items(),key=lambda q:q[1]); return 100*(v[-1]**(1/n)-1),100*mdd,r.mean()/r.std(ddof=1)*245**.5,w[0],100*w[1],100*(v/np.maximum.accumulate(np.r_[1.,v])[1:]-1<-.2).mean()
MR=json.load(open(W+'main_ret.json'))
def main(seg): return MR[seg]['ds'],np.array(MR[seg]['r'])
