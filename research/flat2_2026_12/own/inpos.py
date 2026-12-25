"""手上有台指多單的日子，早盤單／夜盤單還有沒有用？和多單同向＝加碼、反向＝當天先減碼。2015/6～2026/12。"""
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/w')
from sz0 import *
from base_short import gap10 as G,night as N
K=np.isin(STATE,['long','post','short','flat','0050']); f=lambda x:'%4d筆 勝%4.1f%% %+.3f t%4.1f'%(len(x),100*(x>0).mean(),x.mean(),tstat(x)) if len(x)>4 else '%d筆'%len(x)
g=G(mask=K); n=N(mask=None)
for lab,(r,s,x,*_),off in (('早盤單',g,0),('夜盤單',n,1)):
    st=STATE[r-off] if off else STATE[r]; y=YR[r]; ok=np.isin(st,['long','post','short','flat','0050']); r,s,x,st,y=r[ok],s[ok],x[ok],st[ok],y[ok]
    print(lab,'｜'.join('%s %s'%(k,f(x[st==k])) for k in ('flat','0050','long','post','short')))
    m=st=='long'; print('   有多單：做多',f(x[m&(s>0)]),'｜做空',f(x[m&(s<0)]),'｜做空 2015～20',f(x[m&(s<0)&(y<=2020)]),'｜2021～26',f(x[m&(s<0)&(y>=2021)]))
    print('   抱0050：做多',f(x[(st=='0050')&(s>0)]),'｜做空',f(x[(st=='0050')&(s<0)])); print('   空手：做多',f(x[(st=='flat')&(s>0)]),'｜做空',f(x[(st=='flat')&(s<0)]))
