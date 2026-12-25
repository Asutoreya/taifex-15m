"""要做幾筆才分得出『優勢還在』和『沒優勢』：兩招每年約 33 筆，真實損益分布平移成平均＝一半優勢／0。"""
import warnings; warnings.filterwarnings('ignore')
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/w')
from sz0 import *
g=gap10(mask=NOPOS)[2]; n=night(mask=NF)[2]; rng=np.random.default_rng(3); pg=261/11.5/(261/11.5+99/9.6); print('每年筆數 %.0f'%(261/11.5+99/9.6))
def draw(h,k,N=40000):
    z=rng.random((N,k))<pg; a=rng.choice(g-(1-h)*g.mean(),(N,k)); b=rng.choice(n-(1-h)*n.mean(),(N,k)); return np.where(z,a,b)
for k in (15,30,65,100,165):
    A,B,C=(draw(h,k).mean(1) for h in (1.,.5,0.)); print('%3d 筆：平均 >+0.05 的機率 全優勢 %.0f%%、一半 %.0f%%、沒優勢 %.0f%% ｜平均 <0：%.0f%%、%.0f%%、%.0f%%'%(k,100*(A>.05).mean(),100*(B>.05).mean(),100*(C>.05).mean(),100*(A<0).mean(),100*(B<0).mean(),100*(C<0).mean()))
