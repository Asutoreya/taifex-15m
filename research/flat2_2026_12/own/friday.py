"""空手的週五（與連假前）晚上：現在規則不做，因為隔天沒開盤。改成美股開盤 30 分順勢、抱到清晨 04:59 平倉（不留過週末），有沒有一樣的效果？和平日晚上用同一種出場比。"""
import warnings; warnings.filterwarnings('ignore')
import sys,itertools; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/w')
from sz0 import *
f0=pd.read_csv(PK+'free.csv').set_index('date'); FR=np.zeros(ND,bool); WK=np.zeros(ND,bool)
for d,r in f0.iterrows():
    if d in DIX and r.nfree and r.usopen: (WK if r.nextcal else FR)[DIX[d]]=True
a=np.arange(ND); u=np.where(DST,390,450)
def go(m,th=.15,mm=30,sl=.75,ex='ngt',cost=COST):
    p0=nO[a,u]; q=(nO[a,u+mm]-p0)/PA; s=np.where(np.abs(q)>th,np.sign(q),0); r=np.flatnonzero(m&HASN&np.isfinite(q)&(s!=0)); e=nO[r,(u+mm)[r]]
    R=walk(nO,nH,nL,nC,r,(u+mm)[r],np.full(len(r),839),s[r].astype(np.int64),sl*PA[r],np.zeros(len(r))); p=R[:,0].copy(); h=R[:,1]==0
    if ex=='open': p[h]=(s[r]*(day_o[r]-e))[h]
    k=np.isfinite(p); return r[k],(p/PA[r]-cost*e/PA[r])[k]
g=lambda x:'%3d筆 勝%4.1f%% %+.3f t%5.2f'%(len(x),100*(x>0).mean(),x.mean(),tstat(x)) if len(x)>3 else '%d筆'%len(x)
print('符合的晚上：平日',WK.sum(),'週五／連假前',FR.sum())
for ex,n in (('ngt','抱到 04:59'),('open','抱到下一個 08:45')):
    print(n,'｜空手平日',g(go(WK,ex=ex)[1]),'｜空手週五',g(go(FR,ex=ex)[1]))
K=np.array([d>='2017-05-16' for d in DATES]); nx=np.array([(pd.Timestamp(DATES[i])-pd.Timestamp(PREVD[i])).days==1 for i in range(ND)])
print('全部晚上 抱到 04:59 ｜平日',g(go(K&nx)[1]),'｜週五',g(go(K&~nx)[1])); r,x=go(FR); print('空手週五逐年',{int(y):(len(v),round(v.sum(),1)) for y,v in pd.Series(x).groupby(YR[r])},'拿掉最好3筆 %+.3f'%(np.sort(x)[:-3].mean() if len(x)>6 else np.nan))
for nm,m in (('空手週五',FR),('全部週五',K&~nx),('空手平日',WK)):
    A=[go(m,th=t,mm=b,sl=c)[1] for t,b,c in itertools.product((.05,.1,.15,.2,.25),(15,20,30,45,60),(.5,.75,1.))]; mu=np.array([v.mean() for v in A if len(v)>4]); print(nm,'鄰近 %d 組 中位 %+.3f 正的 %.0f%%'%(len(mu),np.median(mu),100*(mu>0).mean()))
