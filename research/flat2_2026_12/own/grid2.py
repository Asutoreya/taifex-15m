"""兩招的鄰近參數整片：正的比例、中位平均；全部日子的 t。"""
import warnings; warnings.filterwarnings('ignore')
import sys,itertools; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/w')
from sz0 import *
for nm,m in (('空手',FLAT),('無台指部位',NOPOS),('全部日子',ok)):
    A=[gap10(th=a,k=b,sl=c,tp=d,mask=m)[2] for a,b,c,d in itertools.product((.1,.15,.2,.25,.3),(44,59,74,89,104,119),(.5,.75,1.),(1.,1.5,2.,9.))]; mu=np.array([v.mean() for v in A]); print('早盤 %s %d 組：中位 %+.3f、正的 %.0f%%、最差 %+.3f、t 中位 %.2f'%(nm,len(A),np.median(mu),100*(mu>0).mean(),mu.min(),np.median([tstat(v) for v in A]))); x=gap10(mask=m)[2]; print('   現行 %d 筆 勝 %.1f%% %+.3f t %.2f'%(len(x),100*(x>0).mean(),x.mean(),tstat(x)))
K=np.array([d>='2017-05-16' for d in DATES])
for nm,m in (('空手的晚上',NF),('全部晚上',K)):
    A=[night(th=a,mm=b,sl=c,mask=m)[2] for a,b,c in itertools.product((.05,.1,.15,.2,.25),(15,20,30,45,60,75),(.5,.75,1.))]; mu=np.array([v.mean() for v in A]); print('夜盤 %s %d 組：中位 %+.3f、正的 %.0f%%、最差 %+.3f、t 中位 %.2f'%(nm,len(A),np.median(mu),100*(mu>0).mean(),mu.min(),np.median([tstat(v) for v in A]))); x=night(mask=m)[2]; print('   現行 %d 筆 勝 %.1f%% %+.3f t %.2f'%(len(x),100*(x>0).mean(),x.mean(),tstat(x)))
