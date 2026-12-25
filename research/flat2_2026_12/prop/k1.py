"""K1 停損寬度 vs 每 1% 風險賺多少：gap10、night、早盤修正。停損時多滑 0.02 ATR（tight 停損更怕滑價）。"""
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/prop')
from acct import *
SLIP=.02
def rep(lab,x,why,sl): x=x-np.where(why==1,SLIP,0); return f'{lab} {len(x)}筆 {x.mean():+.3f}（停損 {np.mean(why==1)*100:.0f}%）每冒 1% 賺 {x.mean()/sl:+.3f}% t{tstat(x):.1f}'
print('gap10（tp 1.5）'); 
for sl in (.3,.4,.5,.6,.75,1.,1.25,9.):
    o=[]
    for n,m in (('沒台指',NOPOS),('空手',FLAT),('全部',bs.ok)): r,s_1,x,R=bs.gap10(sl=sl,mask=m); o.append(rep(n,x,R[:,1],sl))
    print('  停損',sl,' ｜ '.join(o))
print('night（不看方向）')
for sl in (.3,.4,.5,.6,.75,1.,9.):
    o=[]
    for n,m in (('空手隔天有開',N.PF1),('沒台指',N.PN),('全部',np.ones(ND,bool))): r,s_1,x,R=bs.night(sl=sl,mask=m); o.append(rep(n,x,R[:,1],sl))
    print('  停損',sl,' ｜ '.join(o))
print('night 同向')
for sl in (.3,.4,.5,.6,.75,1.,9.):
    o=[]
    for n,m in (('空手隔天有開',N.PF1),('抱0050隔天有開',N.P51),('沒台指',N.PN),('全部',np.ones(ND,bool))): r,s_1,x,R=N.nightgc(0.,.15,30,sl=sl,mask=m); o.append(rep(n,x,R[:,1],sl))
    print('  停損',sl,' ｜ '.join(o))
print('早盤修正（>.4 → 10:00）')
for sl in (.2,.3,.4,.5,.6,.75,1.,9.):
    o=[]
    for n,m in (('空手',FLAT&KN),('抱0050',NOPOS&~FLAT&KN),('全部',ok&KN)):
        s_=np.where((abs(L90)>.4),-np.sign(L90),0); r=np.flatnonzero(ok&m&(s_!=0)&np.isfinite(L90)); R=walk(dO,dH,dL,dC,r,np.zeros(len(r),np.int64),np.full(len(r),74),s_[r].astype(np.int64),sl*PA[r],np.zeros(len(r))); x=R[:,0]/PA[r]-COST*day_o[r]/PA[r]; o.append(rep(n,x,R[:,1],sl))
    print('  停損',sl,' ｜ '.join(o))
