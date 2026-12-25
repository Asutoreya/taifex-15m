"""H7 台指後段走勢拆成『跟著美股』和『台指自己多走的』：哪一段隔天早上會修正？（UDF／UNF 2017～2023/3；標普 CFD 2017/5～2020/5）"""
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/prop')
from h1 import *
import statsmodels.api as sm, fx as F
an=np.arange(ND); lt=(nC[:,-1]-nC[a,u+89])/PC*100; y=(dC[:,74]-day_o)/PC*100; at=PA/PC*100; w=lambda x:np.clip(x,-4,4)
def reg(us,lab):
    q=ok&np.isfinite(lt)&np.isfinite(us)&np.isfinite(y)
    b=sm.OLS(w(lt[q]),sm.add_constant(w(us[q]))).fit(); fit=np.full(ND,np.nan); fit[q]=b.fittedvalues; res=lt-fit
    print(lab,'n',q.sum(),'台指後段 = %.2f×美股後段，R2 %.2f'%(b.params[1],b.rsquared))
    for l2,M in (('全部',ok),('季線下',~UP),('季線上',UP),('沒台指',NOPOS),('空手',FLAT)):
        m=q&M; r=sm.OLS(w(y[m]),sm.add_constant(np.column_stack([w(fit[m]),w(res[m])]))).fit(cov_type='HC1'); print('   ',l2,'n',m.sum(),'跟美股的部分 %.3f(t%.1f) 自己多走的 %.3f(t%.1f)'%(r.params[1],r.tvalues[1],r.params[2],r.tvalues[2]))
for k in ('UDF','UNF'): q=prod(k); reg(np.where(q.HN,(q.nC[:,-1]-q.nC[an,u+89])/q.PC0*100,np.nan),k)
for k in ('SPX500_USD','NAS100_USD'):
    X_=F.fx(k); D=pd.DatetimeIndex(PREVD); p1=F.pat(X_,F.tmin(D,1100,'America/New_York'),stale=30); p2=F.pat(X_,F.tmin(D,1600,'America/New_York'),stale=30); reg((p2/p1-1)*100,k)
