"""兩招：成本 ×1、×2、×3、進場晚 1～5 分鐘的平均（ATR）。"""
import warnings; warnings.filterwarnings('ignore')
import sys,inspect; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/w')
from sz0 import *
print(inspect.signature(gap10),inspect.signature(night))
f=lambda x:'%d筆 %.1f%% %+.3f t%.2f'%(len(x),100*(x>0).mean(),x.mean(),tstat(x))
for m in (1,2,3,4):
    print('成本×%d'%m,'早盤',f(gap10(mask=NOPOS,cost=COST*m)[2]),'｜夜盤',f(night(mask=NF,cost=COST*m)[2]))
for x,nm in ((gap10(mask=NOPOS)[2],'早盤'),(night(mask=NF)[2],'夜盤')): y=np.sort(x); print(nm,'拿掉最好 5 筆 %+.3f、拿掉最好 10 筆 %+.3f、最差一筆 %.2f、最多連賠 %d'%(y[:-5].mean(),y[:-10].mean(),y[0],max(len(q) for q in ''.join('L' if v<=0 else 'W' for v in x).split('W'))))
