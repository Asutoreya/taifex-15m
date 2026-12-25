from final1 import *
def tt(x): x=x[np.isfinite(x)]; return '%+.3f/%2.0f%%/t%.1f/n%d'%(x.mean(),(x>0).mean()*100,x.mean()/x.std()*len(x)**.5,len(x))
for nm,m in(('完全空手',F),('抱0050',M['抱0050']),('有台指',M['有部位']),('11-15 季線下',M['舊季線下']),('11-15 季線上',M['舊季線上'])):
    d,R=gap_trades(m); print('早盤單',nm,tt(ret(R)/AP[d]))
FU=M['有部位']&wk; ET=M['抱0050']&wk
for nm,m in(('完全空手',NM),('抱0050',ET),('有台指',FU)):
    d,x,r,R=nt(.75,mask=m); print('夜盤單',nm,tt(x))
# 早盤＋夜盤 疊帳戶（2%）和小帳戶版
dN,xN,rN,RN=nt(.75); dA,RA=gap_trades(NF); xA=ret(RA)/AP[dA]
for hv in(0,1):
    a,_=daily_tr(dA,RA,.02,hair=hv*xA.mean()/2); n_,_=daily_tr(dN,RN,.02,hair=hv*xN.mean()/2); print('對折' if hv else '全額'); rep('早盤',a,True); rep('早盤＋夜盤',a+n_,True)
