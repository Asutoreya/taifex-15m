"""四個短單有沒有隨時間變弱（我自己的引擎）：早盤逆勢、早盤跳空、夜盤、夜盤同向；逐年平均與 2023 前後。"""
import warnings; warnings.filterwarnings('ignore')
import sys,io,contextlib; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/w')
with contextlib.redirect_stdout(io.StringIO()): from n50b import *; from rev1 import rev
okd=np.array([d>='2017-05-16' for d in DATES]); Y=np.array([int(d[:4]) for d in DATES])
def show(n,r,x):
    y=Y[r]; o=pd.Series(x).groupby(y).agg(['size','mean']); print(n,'｜2023 以前',g(x[y<2023]),'｜2023 以後',g(x[y>=2023])); print('    逐年',' '.join('%d:%d筆%+.2f'%(k,int(v['size']),v['mean']) for k,v in o.iterrows())); T=y+np.array([pd.Timestamp(DATES[i]).dayofyear/366 for i in r]); X=np.c_[np.ones(len(T)),T-T.mean()]; b=np.linalg.lstsq(X,x,rcond=None)[0]; e=x-X@b; se=(e.var()*len(x)/(len(x)-2)/((T-T.mean())**2).sum())**.5; print('    每年變化 %+.3f ATR（t %.1f）'%(b[1],b[1]/se))
for th in (.35,.4,.5):
    for n,m in (('全部日子',okd),('無台指部位',NOPOS&okd),('空手',FLAT&okd)): r,s,x=rev(th=th,ex=74,sl=.75,mask=m)[:3]; show('早盤逆勢 >%.2f %s'%(th,n),r,x)
r,s,x,_=gap10(mask=ok); show('早盤跳空 全部日子 2011～',r,x); r,s,x,_=gap10(mask=NOPOS); show('早盤跳空 無台指部位',r,x)
for n,f,m in (('夜盤（不看方向）全部晚上',0,KN&base),('夜盤（不看方向）空手夜',0,NF),('夜盤同向 全部晚上',1,KN&base),('夜盤同向 抱0050夜',1,M5)): z=pn(sg(30,.15,0.,f),BB[(30,.75)]); k=np.flatnonzero(np.isfinite(z)&m); show(n,k,z[k])
