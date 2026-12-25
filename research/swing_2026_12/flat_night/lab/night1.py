"""夜盤單：美股開盤 60 分鐘後，台指離美股開盤價超過門檻就順勢，用 1 分K 高低點模擬停損；出場比較 04:59、隔天 08:45 開盤、隔天 13:44。"""
import os,sys; os.environ['TECHW']='/home/claude/work/tech'; os.environ['ATRN']='20'; sys.path.insert(0,'/home/claude/work/repo/research/swing_2026_12/flat_tech')
import warnings; warnings.filterwarnings('ignore')
from eng import *; from eng import _first
import datetime as dt, pandas as pd
from noise2 import states
def dst(s):
    x=dt.date.fromisoformat(s); a=dt.date(x.year,3,8); a+=dt.timedelta((6-a.weekday())%7); b=dt.date(x.year,11,1); b+=dt.timedelta((6-b.weekday())%7); return a<=x<b
US=np.array([-150 if dst(d) else -90 for d in DATES]); M=states(None); A=PA
NN=np.flatnonzero((N0>=0)&(N1-N0>500)&np.isfinite(A)); AP=A/PC
def px(k):
    i=np.full(ND,-1); i[NN]=at(NN,0,(US+k)[NN]); return i
def sig(m0=60,th=.2,ref='open'):
    i0=px(1); i1=px(m0); ok=(i0>=0)&(i1>=0); x=np.full(ND,np.nan); r=C[i0] if ref=='open' else None
    x[ok]=(C[i1[ok]]-O[i0[ok]])/A[ok]; s=np.where(np.abs(x)>th,np.sign(x),0.); s[~ok]=0; return i1+1,s,x
def trade(m0=60,th=.2,sl=.5,tp=0.,ex='night',cost=COST,mask=None,flip=1,delay=0):
    e,s,x=sig(m0,th); d=np.flatnonzero((s!=0)&(mask if mask is not None else True)); i0=e[d]+delay
    if ex=='night': dl=N1[d]-1
    elif ex=='us': dl=at(d,0,(US+389)[d])          # 美股收盤前一分鐘
    elif ex=='open': dl=at(d,1,526)
    elif ex=='day': dl=at(d,1,824)
    ok=(i0>0)&(dl>i0)&(SES[i0]==0); d,i0,dl=d[ok],i0[ok],dl[ok]; R=run(i0,(s[d]*flip),(sl if sl else 50.)*A[d],tp*A[d],dl); 
    dd=DAY[R[:,0].astype(int)]; r=ret(R,cost); return dd,r/AP[dd],r,R
def line(nm,o,m):
    d,x,r,R=o; day=np.zeros(ND); np.add.at(day,d,r); q=day[m&(N0>=0)]; w=x>0
    if len(x)<5: return print(nm,len(x))
    eq=np.cumsum(x); print('%-34s %3d筆 勝率%3.0f%% 每筆%+.3f ATR t%5.2f 賺賠%.2f/%.2f 停損%2.0f%% 最大回落%5.1f 日夏普%5.2f'%(nm,len(x),w.mean()*100,x.mean(),x.mean()/x.std()*len(x)**.5,x[w].mean(),x[~w].mean(),(R[:,5]==1).mean()*100,(eq-np.maximum.accumulate(np.r_[0,eq])[1:]).min(),q.mean()/(q.std()+1e-12)*252**.5))
if __name__=='__main__':
    F=M['空手']
    for ex,l in(('us','美股收盤前'),('night','04:59'),('open','隔天08:45'),('day','隔天13:44')):
        for sl in(0,.35,.5,.75,1.): line(f'空手 60分>.2 停損{sl} 出{l}',trade(sl=sl,ex=ex,mask=F),F)
    print(); 
    for c in('空手_15to18','空手_18to22','空手_22to26','抱0050','有部位','季線下全部','季線上全部'): line(c+' 60分>.2 停損.5 夜盤收',trade(mask=M[c]),M[c])
    d,x,r,R=trade(mask=F); y=YR[d]; print('逐年',{int(q):(round(float(x[y==q].sum()),2),int((y==q).sum())) for q in np.unique(y)}); print('做多',np.mean(x[R[:,2]>0]).round(3),(R[:,2]>0).sum(),'做空',np.mean(x[R[:,2]<0]).round(3),(R[:,2]<0).sum())
    for c in(.0004,.0006): line(f'成本{c*1e4:.0f}bp',trade(mask=F,cost=c),F)
    for dl in(1,5,10,15,30): line(f'晚{dl}分',trade(mask=F,delay=dl),F)
