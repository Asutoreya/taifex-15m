"""C2 美股開盤前的走勢（13:45 收盤→美股開盤）會不會在美股開盤後 30～120 分鐘拉回？逆勢單的損益（ATR，含成本）。"""
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/prop')
from lib import *
a=np.arange(ND); u=np.where(DST,390,450); BL=PC<MA60; PF=np.r_[False,FLAT[:-1]]&FLAT; n8=HASN&~SYN&np.isfinite(PA)
import statsmodels.api as sm
G=(nO[:,0]-PC)/PA; pre={'13:45→15:00':G,'15:00→美開':(nO[a,u]-nO[:,0])/PA,'13:45→美開':(nO[a,u]-PC)/PA,'美開前60分':(nO[a,u]-nO[a,u-60])/PA,'美開前180分':(nO[a,u]-nO[a,u-180])/PA}
for hd in (15,30,60,90,120): 
    y=(nC[a,u+hd-1]-nO[a,u])/PA; o=[]
    for nm,x in pre.items():
        r=[]
        for m in (n8,n8&BL,n8&~BL,n8&PF): q=m&np.isfinite(x)&np.isfinite(y); c=np.corrcoef(np.clip(x[q],-3,3),np.clip(y[q],-3,3))[0,1]; r.append('%.1f'%(c*q.sum()**.5))
        o.append(nm+' '+'/'.join(r))
    print(f'美開後{hd}分 相關t（全部/季線下/季線上/空手）｜',' ｜ '.join(o))
def fade(x,th,hd,m,sl=.75,cost=COST,delay=0,side=-1):
    s=np.where(abs(x)>th,side*np.sign(x),0); r=np.flatnonzero(m&(s!=0)&np.isfinite(x)); e=u[r]+delay; R=walk(nO,nH,nL,nC,r,e,u[r]+hd-1,s[r].astype(np.int64),sl*PA[r],np.zeros(len(r))); z=R[:,0]/PA[r]-cost*nO[r,e]/PA[r]; return r,s[r],z,R
if __name__=='__main__':
    for nm in ('13:45→15:00','13:45→美開','15:00→美開'):
        x=pre[nm]
        for th in (.1,.2,.3,.5):
            print(nm,'>%.1f'%th,' '.join('｜%d分 全 %d %+.3f t%.1f 下 %+.3f t%.1f 空手 %d %+.3f t%.1f'%((hd,)+(lambda r,z:(len(z),np.nanmean(z),tstat(z),np.nanmean(z[BL[r]]),tstat(z[BL[r]]),PF[r].sum(),np.nanmean(z[PF[r]]),tstat(z[PF[r]])))(*[fade(x,th,hd,n8)[i] for i in (0,2)])) for hd in (30,60,90)))
