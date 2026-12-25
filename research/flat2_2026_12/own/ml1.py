"""10:00 之後到 13:44 的走勢，用多個特徵的小模型（逐年往前訓練）能不能比 gap10 那條簡單規則好？全部日子訓練，看沒有台指部位的日子。單位 ATR。"""
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/w')
from sz0 import *
pc_=pd.Series(day_c).ffill().values
from sklearn.linear_model import RidgeCV
from sklearn.ensemble import GradientBoostingRegressor,ExtraTreesRegressor
import warnings; warnings.filterwarnings('ignore')
def feats(k):      # k＝決定時間那一分鐘的欄（用它的收盤）
    p=dC[:,k]; hh=np.array([np.nanmax(dH[i,:k+1]) if np.isfinite(dH[i,0]) else np.nan for i in range(ND)]); ll=np.array([np.nanmin(dL[i,:k+1]) if np.isfinite(dL[i,0]) else np.nan for i in range(ND)])
    nr=np.where(HASN,(NGT_C-PC)/PA,0.); prev=(PC-lag(day_o))/PA; r5=(PC-lag(pc_,6))/PA; m60=(PC/MA60-1)/(PA/PC); vol=PA/PC; cv=np.nancumsum(dV[:,:k+1],axis=1)[:,-1]; vr=np.log(cv/np.maximum(lag(pd.Series(cv).rolling(20).mean().values),1))
    F=dict(gap=g,mom=(p-day_o)/PA,night=nr,prev=prev,r5=r5,m60=m60,vol=vol*50,rng=(hh-ll)/PA,pos=(p-ll)/np.maximum(hh-ll,1e-9)-.5,vr=vr); X_=pd.DataFrame(F); X_['gm']=X_.gap*(np.sign(X_.gap)==np.sign(X_.mom)); X_['gapabs']=X_.gap*abs(X_.gap); X_['vr']=X_.vr.replace([np.inf,-np.inf],np.nan).clip(-3,3).fillna(0); return X_.replace([np.inf,-np.inf],np.nan)
def wf(X_,y,mdl,start=2015,mask=None):
    pr=np.full(ND,np.nan); good=X_.notna().all(axis=1).values&np.isfinite(y)
    for yr in range(start,2027):
        tr=good&(YR<yr); te=good&(YR==yr); mu,sd=X_[tr].mean(),X_[tr].std().replace(0,1.); A=((X_-mu)/sd).clip(-4,4); m=mdl(); m.fit(A[tr],np.clip(y[tr],-1.5,1.5)); pr[te]=m.predict(A[te])
    return pr
M={'嶺回歸':lambda:RidgeCV(alphas=[10,100,1000,3000]),'小提升樹':lambda:GradientBoostingRegressor(n_estimators=80,max_depth=2,learning_rate=.04,subsample=.5,min_samples_leaf=60,random_state=0),'極隨機樹':lambda:ExtraTreesRegressor(300,min_samples_leaf=40,max_features=.5,random_state=0,n_jobs=2)}
y15=np.array([d>='2015-06-15' for d in DATES])
for t0,k in (('09:30',44),('10:00',74),('11:00',134)):
    X_=feats(k); e=dO[:,k+1]; y=(dC[np.arange(ND),ENDC]-e)/PA; y[~ok]=np.nan; c=COST*e/PA
    for nm,mdl in M.items():
        pr=wf(X_,y,mdl); s=[]
        for q in (0,.03,.06,.1):
            m=np.isfinite(pr)&(abs(pr)>q)&y15; x=np.sign(pr)*y-c
            s.append('>%.2f 全%s｜無部位%s｜空手%s'%(q,desc(x[m]),desc(x[m&NOPOS]),desc(x[m&FLAT])))
        gd=np.isfinite(pr)&np.isfinite(y)&y15; print(t0,nm,'預測相關 %.3f（無部位 %.3f）'%(np.corrcoef(pr[gd],y[gd])[0,1],np.corrcoef(pr[gd&NOPOS],y[gd&NOPOS])[0,1])); print('   '+'\n   '.join(s))
r,s_,x,R=gap10(mask=NOPOS); print('gap10 對照',desc(x)); r,s_,x,R=gap10(mask=y15); print('gap10 全部日子 2015/6 起',desc(x))
