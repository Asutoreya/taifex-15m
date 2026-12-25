"""我自己先看一眼：美股開盤 90 分以後到 05:00 走很大 → 隔天 08:45 逆勢、10:00 出。純時間進出（不放停損）＋放停損 0.75。扣 0.025%。"""
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/w')
from sz0 import *
a=np.arange(ND); u=np.where(DST,390,450); ok=HASN&~SYN&np.isfinite(PA); nc=nC[:,-1]; f=lambda x:'%4d筆 勝%4.1f%% %+.3f t%4.1f'%(len(x),100*(x>0).mean(),x.mean(),tstat(x)) if len(x)>4 else '%d筆'%len(x)
def rev(k=90,th=.35,ex=74,mask=None,fr=None,sl=None):
    mv=(nc-nC[a,u+k-1])/PA if fr is None else fr; m=ok&(abs(mv)>th)&np.isfinite(mv); m&=mask if mask is not None else True; r=np.flatnonzero(m); s=-np.sign(mv[r]).astype(int)
    if sl is None: x=s*(dC[r,ex]-day_o[r])/PA[r]-COST*day_o[r]/PA[r]
    else: R=walk(dO,dH,dL,dC,r,np.zeros(len(r),int),np.full(len(r),ex),s.astype(np.int64),sl*PA[r],np.zeros(len(r))); x=R[:,0]/PA[r]-COST*day_o[r]/PA[r]
    return r,s,x
if __name__=='__main__':
    for ex in (29,59,74,104):
        for th in (.2,.35,.5):
            r,s,x=rev(th=th,ex=ex); y=YR[r]; print('出場 08:45+%d 門檻%.2f 全部 %s｜17-21 %s｜22-26 %s｜季線下 %s｜沒台指 %s｜空手 %s'%(ex+1,th,f(x),f(x[y<=2021]),f(x[y>=2022]),f(x[BELOW[r]]),f(x[NOPOS[r]]),f(x[FLAT[r]])))
