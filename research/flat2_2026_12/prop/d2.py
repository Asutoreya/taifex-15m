"""D2 個股期貨橫斷面：過去 n 天報酬排名 → 買前 20%、空後 20%（動能）或相反（反轉）；每 h 天換一次（h 個起點平均）。成本＝每檔價差估計。流動性：前 20 天平均量 ≥200 口。"""
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/prop')
from a2 import *
f=CA+'ssf_daily.pkl'
if not os.path.exists(f):
    R,V,Cc,G,I_={}, {}, {}, {}, {}
    for k in SSF:
        q=prod(k); R[k]=q.RC; V[k]=np.nansum(np.nan_to_num(q.dV),axis=1); Cc[k]=[cst(k,y) for y in YR]; G[k]=q.OP/q.PC0-1; I_[k]=q.CL/q.OP-1
    pd.to_pickle([pd.DataFrame(x,index=pd.to_datetime(DATES)) for x in (R,V,Cc,G,I_)],f)
R,V,Cc,G,I_=pd.read_pickle(f); ix=R.index[(R.notna().sum(axis=1)>5)]; R,V,Cc,G,I_=(x.loc[ix] for x in (R,V,Cc,G,I_)); R=R.where(R.abs()<.12)
liq=(V.rolling(20,min_periods=10).mean().shift(1)>=200)
UP_=pd.Series(PC>MA60,index=pd.to_datetime(DATES)).reindex(ix); FL_=pd.Series(FLAT,index=pd.to_datetime(DATES)).reindex(ix)
print('每天可用檔數',liq.sum(axis=1).groupby(ix.year).mean().round(0).to_dict())
def xs(score,h,sign=1,q=.2,cost=True):
    """score：用當天收盤前資料；隔天起持有 h 天，h 個起點平均。"""
    s=score.where(liq); rk=s.rank(axis=1,pct=True); n=s.notna().sum(axis=1); L=(rk>1-q).astype(float); S=(rk<=q).astype(float); w=(L.div(L.sum(axis=1).replace(0,np.nan),axis=0)-S.div(S.sum(axis=1).replace(0,np.nan),axis=0)).where(n>=10).fillna(0)*sign
    W=sum(w.iloc[::1].shift(j) for j in range(1,h+1))/h; r=(W*R).sum(axis=1); c=(W.diff().abs()*Cc/2).sum(axis=1) if cost else 0; return r-c,W
def st(y,m=None): y=y if m is None else y[m]; return '%+.2f'%(y.mean()/y.std()*252**.5) if len(y)>30 and y.std()>0 else 'na'
if __name__=='__main__':
    ok=ix>='2013'
    for nm,sc in [(f'報酬{n}日',(1+R.fillna(0)).rolling(n).apply(np.prod,raw=True)-1) for n in (1,3,5,10,20,60,120)]+[('250日扣最近20日',(1+R.fillna(0)).rolling(230).apply(np.prod,raw=True).shift(20)-1),('隔夜20日',G.rolling(20).mean()),('日內20日',I_.rolling(20).mean()),('低波動60日',-R.rolling(60).std())]:
        for h in (1,5,20):
            for lab,sg in (('動能',1),):
                g,_=xs(sc,h,sg,cost=False); y,W=xs(sc,h,sg); m=ok; print(nm.ljust(10),f'持有{h:2d}天 做多高分：毛夏普',st(g,m),'季線下',st(g,m&~UP_),'空手',st(g,m&FL_),'｜13-17',st(g,m&(ix<'2018')),'18-23',st(g,m&(ix>='2018')),'｜淨(順)',st(y,m),'淨(反)',st(xs(sc,h,-1)[0],m),'空手淨(順)',st(y,m&FL_),'空手淨(反)',st(xs(sc,h,-1)[0],m&FL_))
