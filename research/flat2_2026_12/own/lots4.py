"""口數看波動，只改早盤單（夜盤單維持 2%）：40／60／100／200 萬整數口；以及『只加不減』（高波動 3%、其餘 2%）。"""
import sys,io,contextlib; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/w')
with contextlib.redirect_stdout(io.StringIO()): from lots3 import *
def sim2(cap,glo,ghi,nlo=.02,nhi=.02,th=.015,IDX=38300.,hair=0.):
    D=RR; ap=D.ap.values; atr=ap*IDX*10; G=(D.k=='g').values; hi=ap>=th; L=cap*np.where(G,np.where(hi,ghi,glo),np.where(hi,nhi,nlo)); a75,a50=D.x75.values-hair*RR.x75.mean(),D.x50.values-hair*RR.x50.mean()
    q=np.floor(L/(.75*atr)); sl=np.where(q>=1,.75,.5); x=np.where(q>=1,a75,a50); q=np.where(q>=1,q,np.floor(L/(.5*atr))); p=pd.Series(q*x*atr/cap).groupby(D.r.values).sum(); e=p.cumsum().values; dd=(e-np.maximum.accumulate(np.r_[0,e])[1:]).min(); return p.sum()*100/yrs,dd*100,p.sum()/(p.std()*len(p)**.5)/yrs**.5,(q*sl*atr/cap).mean()*100
for cap in (3e5,4e5,5e5,6e5,8e5,1e6,2e6):
    print('%3d 萬'%(cap/1e4),' ｜ '.join('%s %+.1f/%.1f/%.2f'%(n,*sim2(cap,*a)[:3]) for n,a in (('現在 2%',(.02,.02)),('只改早盤 3/1.5',(.015,.03)),('早盤高波動 3、其餘 2',(.02,.03)),('兩招都改',(.015,.03,.015,.03)))),' 優勢對折：',' ｜ '.join('%+.1f/%.1f'%sim2(cap,*a,hair=.5)[:2] for a in ((.02,.02),(.015,.03),(.02,.03))))
