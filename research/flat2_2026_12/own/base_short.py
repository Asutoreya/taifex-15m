"""用自己的矩陣重算兩個已上線短單的基準（gap10、night）。"""
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/w')
from px import *
ok=np.isfinite(PA)&np.isfinite(day_o)&~SYN
REF=np.where(HASN,NGT_C,PC); g=(day_o-REF)/PA; ENDC=np.where(SETT,283,298)
def gap10(th=.2,k=74,sl=.75,tp=1.5,mask=ok,delay=0,cost=COST):
    p=dC[:,k]; s=np.where((abs(g)>th)&(np.sign(p-day_o)==np.sign(g)),np.sign(g),0); r=np.flatnonzero(mask&ok&(s!=0)&np.isfinite(dO[:,k+1+delay])); e=np.full(len(r),k+1+delay)
    R=walk(dO,dH,dL,dC,r,e,ENDC[r],s[r].astype(np.int64),sl*PA[r],tp*PA[r]); return r,s[r],R[:,0]/PA[r]-cost*dO[r,k+1+delay]/PA[r],R
def night(th=.15,mm=30,sl=.75,mask=None,cost=COST,nxt=True):
    u=np.where(DST,390,450); a=np.arange(ND); p0=nO[a,u]; p1=nO[a,u+mm]; x=(p1-p0)/PA_N; s=np.where(abs(x)>th,np.sign(x),0); m=HASN&np.isfinite(x)&(s!=0)
    if mask is not None: m&=mask
    r=np.flatnonzero(m); R=walk(nO,nH,nL,nC,r,(u+mm)[r],np.full(len(r),839),s[r].astype(np.int64),sl*PA_N[r],np.zeros(len(r))); e=nO[r,(u+mm)[r]]; pn=R[:,0].copy(); hold=R[:,1]==0
    pn[hold]=(s[r]*(day_o[r]-e))[hold]; return r,s[r],pn/PA_N[r]-cost*e/PA_N[r],R
PA_N=PA   # 夜盤屬於下一個交易日；ATR＝前一個日盤收盤算的
if __name__=='__main__':
    y15=np.array([d>='2015-06-15' for d in DATES])
    for lab,m in (('gap10 無台指部位',NOPOS),('gap10 完全空手',FLAT),('gap10 抱0050',NOPOS&~FLAT),('gap10 全部2011起',ok)): r,s,x,R=gap10(mask=m); print(desc(x,lab+' '))
    # 夜盤：前一個交易日收盤後空手、隔天早上也空手（線上條件比這個多：外資、0050 資料到齊、隔天日曆日有開盤）
    PF=np.r_[False,FLAT[:-1]]; nextcal=np.array([ (pd.Timestamp(DATES[i])-pd.Timestamp(PREVD[i])).days==1 for i in range(ND)])
    for lab,m in (('night 空手且隔天開盤',PF&FLAT&nextcal),('night 前一天空手',PF),('night 全部',np.ones(ND,bool))): r,s,x,R=night(mask=m); print(desc(x,lab+' '))
