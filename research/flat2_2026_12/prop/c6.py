"""C6 早盤跳空不等確認、08:46～09:00 就進場 vs 10:00 確認。2011～2017/5（跳空＝昨收→08:45）、2017/5 後（跳空＝05:00→08:45，或昨收→08:45）。進場價＝訊號之後那一分鐘的開盤。"""
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/w'); sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/prop')
from lib import *
ok=np.isfinite(PA)&np.isfinite(day_o)&~SYN; ENDC=np.where(SETT,283,298); N17=np.array([d>='2017-05-16' for d in DATES]); UP=PC>MA60
g1=(day_o-np.where(HASN,NGT_C,PC))/PA; g2=(day_o-PC)/PA
def go(sig,ent,mask,sl=.75,tp=1.5,end=ENDC,cost=COST):
    r=np.flatnonzero(mask&ok&(sig!=0)&np.isfinite(dO[:,ent])); R=walk(dO,dH,dL,dC,r,np.full(len(r),ent),end[r],sig[r].astype(np.int64),sl*PA[r],tp*PA[r]); return r,R[:,0]/PA[r]-cost*dO[r,ent]/PA[r]
f=lambda r,x,m:'%4d %+.3f t%4.1f'%(m[r].sum(),x[m[r]].mean(),tstat(x[m[r]]))
for gn,g in (('05:00→08:45',g1),('昨收→08:45',g2)):
    for th in (.15,.2,.3):
        for ent in (1,2,5,15,30,75):
            s=np.where(abs(g)>th,np.sign(g),0); r,x=go(s,ent,np.ones(ND,bool)); 
            sc=np.where(np.sign(dC[:,ent-1]-day_o)==np.sign(g),s,0); r2,x2=go(sc,ent,np.ones(ND,bool))
            print(gn,'>%.2f'%th,'%02d:%02d 進'%((525+ent)//60,(525+ent)%60),'不確認：11-17/5',f(r,x,~N17),'17/5後',f(r,x,N17),'下',f(r,x,~UP),'沒台指',f(r,x,NOPOS),'空手',f(r,x,FLAT),'‖同側才進：11-17/5',f(r2,x2,~N17),'17/5後',f(r2,x2,N17),'下',f(r2,x2,~UP),'沒台指',f(r2,x2,NOPOS),'空手',f(r2,x2,FLAT))
