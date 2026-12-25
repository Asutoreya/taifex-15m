"""C4 夜盤單（美股開盤 30 分順勢）依「和開盤前走勢同向／反向」拆開。台指與美股三指數。"""
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/w'); sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/prop')
from c3 import *
import base_short as BS
a=np.arange(ND); u=np.where(DST,390,450); pre=(nO[a,u]-PC)/PA; PF=np.r_[False,FLAT[:-1]]&FLAT; BL=PC<MA60
for th in (.1,.15,.2):
    r,s,x,R=BS.night(th=th); al=np.sign(pre[r])*s; big=abs(pre[r])>.2
    for lab,m in (('全部',np.ones(len(r),bool)),('季線下',BL[r]),('空手',PF[r])): print('台指 >%.2f'%th,lab,'同向',desc(x[m&(al>0)]),'｜反向',desc(x[m&(al<0)]),'｜反向且開盤前>0.2',desc(x[m&(al<0)&big]),'｜同向且>0.2',desc(x[m&(al>0)&big]))
for k in ('SPX500_USD','NAS100_USD','US2000_USD'):
    df=addatr(panel(k),k); dn=on(df.index,twdn).shift(1).values==1; A=df.atr; pr=((df.o-df.p16)/A).values; u0=((df.a10-df.o)/A).values; y=((df.c-df.a10)/A).values
    s=np.where(abs(u0)>.15,np.sign(u0),0)
    for lab,m in (('全部',np.ones(len(df),bool)),('台股季線下',dn)): z=s*y-.00015*df.a10.values/A.values; print(k,lab,'同向',desc(z[m&(s!=0)&(np.sign(pr)==s)]),'｜反向',desc(z[m&(s!=0)&(np.sign(pr)==-s)]))
