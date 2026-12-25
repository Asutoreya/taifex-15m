"""C7 午盤延續：10:00→11:30（或別的早盤時段）走勢 → 11:30 順勢抱到 13:44。台指全部／空手／和 gap10 重疊；電子期；歐美日指數（各自開盤後 75～165 分 → 收盤）。
理由：上午有人分批買（賣）沒買完，午後和尾盤避險單繼續推；真的話別的市場的『上午中段→收盤』也該有（Gao 等 2018 的盤中動能是開盤半小時→最後半小時）。"""
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/prop')
from lib import *
import base_short as bs
ok=np.isfinite(PA)&np.isfinite(day_o)&~SYN; UP=PC>MA60; a=np.arange(ND); ENDC=np.where(SETT,283,298)
f=lambda z:(lambda z:'%d %+.3f t%.1f'%(len(z),z.mean(),tstat(z)) if len(z)>2 else '%d'%len(z))(z[np.isfinite(z)])
def mid(k0,k1,th,sl=.75,mask=None,end=ENDC,cost=COST,delay=0):
    q=(dC[:,k1]-(dC[:,k0] if k0>=0 else dO[:,0]))/PA; s=np.where(abs(q)>th,np.sign(q),0); m=ok&(s!=0)&np.isfinite(q)
    if mask is not None: m&=mask
    r=np.flatnonzero(m); e=np.full(len(r),k1+1+delay); R=walk(dO,dH,dL,dC,r,e,end[r],s[r].astype(np.int64),sl*PA[r],np.zeros(len(r))); return r,s[r],R[:,0]/PA[r]-cost*dO[r,k1+1+delay]/PA[r]
if __name__=='__main__':
    rg,sg,xg,_=bs.gap10(mask=ok); gd=np.zeros(ND); gd[rg]=sg
    for k0,k1 in ((74,164),(-1,164),(14,164),(44,164),(74,134),(74,194),(104,194),(74,224),(-1,74)):
        for th in (.1,.15,.2,.3):
            r,s,x=mid(k0,k1,th); m=lambda M:x[M[r]]; g=gd[r]; print(f'欄{k0}→{k1} >{th}',' 全部',f(x),'11–18',f(x[YR[r]<2019]),'19–26',f(x[YR[r]>=2019]),'季線下',f(m(~UP)),'沒台指',f(m(NOPOS)),'空手',f(m(FLAT)),'抱0050',f(m(NOPOS&~FLAT)),'｜當天沒有 gap10',f(x[g==0]),'沒台指且沒 gap10',f(x[(g==0)&NOPOS[r]]),'空手且沒 gap10',f(x[(g==0)&FLAT[r]]),'同向 gap10',f(x[g==s]))
