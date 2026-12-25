"""小帳戶口數規則的穩健性：把『捨去→四捨五入』和『高波動多押』拆開看；門檻、大小、年代、早盤／夜盤、指數水準、優勢打折。"""
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/w')
from sz0 import *
AP=PA/PC; T=[(gap10(mask=NOPOS,sl=.75),gap10(mask=NOPOS,sl=.5),'g'),(night(mask=NF,sl=.75),night(mask=NF,sl=.5),'n')]; yrs=11.53
RR=[]   # (r, atr%, x75, x50, kind)
for A,B,k in T: RR+= [(r,AP[r],a,b,k) for r,a,b in zip(A[0],A[2],B[2])]
RR=pd.DataFrame(RR,columns=['r','ap','x75','x50','k']).sort_values('r'); RR['y']=YR[RR.r]
def sim(D,cap,rnd,lo,hi,th=.015,IDX=38300.,hair=0.,mx=1.5):
    atr=D.ap.values*IDX*10; L=cap*np.where(D.ap.values>=th,hi,lo); a75,a50=D.x75.values-hair*RR.x75.mean(),D.x50.values-hair*RR.x50.mean()
    if rnd: q=np.floor(L/(.75*atr)+.5); q=np.where(q*.75*atr>mx*L,0,q); sl=np.full(len(D),.75); x=a75; q5=np.where(q==0,np.floor(L*mx/(.5*atr)),0); use=(q==0)&(q5>=1); q=np.where(use,1,q); sl=np.where(use,.5,sl); x=np.where(use,a50,x)
    else: q=np.floor(L/(.75*atr)); sl=np.where(q>=1,.75,.5); x=np.where(q>=1,a75,a50); q=np.where(q>=1,q,np.floor(L/(.5*atr)))
    p=pd.Series(q*x*atr/cap).groupby(D.r.values).sum(); e=p.cumsum().values; dd=(e-np.maximum.accumulate(np.r_[0,e])[1:]).min(); return p.sum()*100,dd*100,(q*sl*atr/cap).mean()*100,p.min()*100,p.sum()/(p.std()*len(p)**.5)
f=lambda t,y=yrs:'%+5.1f%%/年 回檔%6.1f%% 平均險%.2f%% 最差%.1f%% 每年夏普%.2f'%(t[0]/y,t[1],t[2],t[3],t[4]/y**.5)
print('—— 只改上限、照舊無條件捨去（單次停損不會超過上限）——')
P=[('現行 2%',(False,.02,.02)),('高3 低1.5',(False,.015,.03)),('高3 低2',(False,.02,.03)),('高2.5 低1.5',(False,.015,.025)),('高3 低1',(False,.01,.03)),('全部 2.5%',(False,.025,.025)),('全部 3%',(False,.03,.03))]
for cap in (3e5,4e5,5e5,6e5,8e5,1e6,2e6):
    print('%3d 萬'%(cap/1e4),' ｜ '.join('%s %+.1f/%.1f/%.2f'%((n,)+(lambda t:(t[0]/yrs,t[1],t[4]/yrs**.5))(sim(RR,cap,*a))) for n,a in P))
print('（每格＝每年%／最大回落%／夏普）')
for cap in (4e5,6e5,1e6):
    print('%d 萬 門檻掃描 高3低1.5'%(cap/1e4),{t:'%.1f/%.1f'%(lambda q:(q[0]/yrs,q[1]))(sim(RR,cap,False,.015,.03,t/100)) for t in (1.,1.2,1.3,1.4,1.5,1.6,1.8,2.,2.5)})
    for lab,D,y in (('2015/6～2020',RR[RR.y<=2020],5.55),('2021～2026',RR[RR.y>=2021],5.98),('早盤單',RR[RR.k=='g'],yrs),('夜盤單',RR[RR.k=='n'],yrs)): print('   ',lab,'現行',f(sim(D,cap,False,.02,.02),y),'｜高3低1.5',f(sim(D,cap,False,.015,.03),y))
    print('    指數水準',{i:['%.1f/%.1f'%(lambda q:(q[0]/yrs,q[1]))(sim(RR,cap,*a,IDX=i)) for a in ((False,.02,.02),(False,.015,.03))] for i in (15000,20000,25000,30000,35000,38300,42000,45000,50000,60000)})
