"""N2 夜盤單的「跳空＋確認」版：gap＝日盤收盤 13:45 → 美股開盤那一分鐘；確認＝美股開盤後 mm 分鐘，還在美股開盤價的同一側（可加門檻）。
停損 0.75 ATR、隔天 08:45 開盤出。依狀態拆：空手、抱0050、有部位；同向／反向。"""
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/prop')
from lib import *
a=np.arange(ND); u=np.where(DST,390,450); BL=PC<MA60; UP=PC>MA60
PST=np.r_[['']*1,STATE[:-1]].astype(object); NXT=STATE     # 夜盤開始前一天的狀態、隔天的狀態
PF=(np.r_[False,FLAT[:-1]])&FLAT; P5=np.r_[False,(STATE=='0050')[:-1]&(BUSY[:-1]==0)]&(STATE=='0050')&(BUSY==0); PN=np.r_[False,NOPOS[:-1]]&NOPOS; KN=np.array([d>='2017-05-16' for d in DATES]); PP=KN&~PN
NEXT1=np.array([(pd.Timestamp(DATES[i])-pd.Timestamp(PREVD[i])).days==1 for i in range(ND)])
def usopen(): return nO[a,u]
def nightgc(tg=.2,t0=0.,mm=30,sl=.75,mask=None,same=1,cost=COST,delay=0,exit_='open',tp=0.,ref=None):
    ref=PC if ref is None else ref; o=nO[a,u]; p1=nO[a,u+mm]; g=(o-ref)/PA; q=(p1-o)/PA; s=np.where(abs(q)>t0,np.sign(q),0)
    if same==1: s=np.where((abs(g)>tg)&(np.sign(g)==s),s,0)
    elif same==-1: s=np.where((abs(g)>tg)&(np.sign(g)==-s),s,0)
    m=HASN&np.isfinite(g)&np.isfinite(q)&(s!=0)&~SYN
    if mask is not None: m&=mask
    r=np.flatnonzero(m); e=(u+mm+delay)[r]; R=walk(nO,nH,nL,nC,r,e,np.full(len(r),839),s[r].astype(np.int64),sl*PA[r],tp*PA[r]); en=nO[r,e]; pn=R[:,0].copy(); h=R[:,1]==0
    if exit_=='open': pn[h]=(s[r]*(day_o[r]-en))[h]
    return r,s[r],pn/PA[r]-cost*en/PA[r],R
if __name__=='__main__':
    ST=[('空手',PF),('空手隔天有開',PF&NEXT1),('抱0050',P5),('沒台指部位',PN),('有台指部位',PP),('全部',HASN),('季線下',BL),('季線上',UP)]
    for tg,t0,mm in ((.0,.15,30),(.2,0.,30),(.2,.05,30),(.2,.1,30),(.2,.15,30),(.1,.1,30),(.3,.1,30),(.2,.1,15),(.2,.1,60)):
        for same in (1,-1):
            print(f'gap>{tg} 開盤後>{t0} {mm}分','同向' if same==1 else '反向','｜'.join(f'{n} '+(lambda z:'%d %+.3f t%.1f'%(len(z),z.mean() if len(z) else 0,tstat(z)))(nightgc(tg,t0,mm,mask=m,same=same)[2]) for n,m in ST))
