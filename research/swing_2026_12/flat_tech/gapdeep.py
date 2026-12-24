import os; os.environ.setdefault('ATRN','20')
from kd2 import *
a=A[DD]; op=dO[DD]; g=(op-REF[DD])/a; ap=(A/PC*100)[DD]; m60=lag(sma(Dd.c,60))[DD]; e=END[DD]; fl=FLAT[DD]&KNOWN[DD]&~INTR[DD]; y=YR[DD]
def t1(m,k,sl,tp,bl=BL): i=nx(DD,1,k); m=m&(i>=0); return desc(run(i[m],sg(g[m]).astype(int),sl*a[m],tp*a[m],e[m]),bl)
conf=lambda k: sg(cl(DD,1,k)-op)==sg(g)
print('跳空大小分組（09:05 確認同向，停損 .75、停利 1.5）')
for nm,r in (('全部日子',np.ones(len(DD),bool)),('空手',fl),('ATR%≤2',ap<=2),('ATR%>2',ap>2),('ATR%>2 空手',(ap>2)&fl),('ATR%>2 季線下',(ap>2)&(PC[DD]<=m60))):
    print(nm)
    for lo,hi in ((.1,.2),(.2,.3),(.3,.5),(.5,9),(.2,9),(.3,9)): m=r&(abs(g)>lo)&(abs(g)<=hi)&conf(545); print('   %.1f～%.1f'%(lo,hi),t1(m,545,.75,1.5) if m.sum()>8 else m.sum())
print('\n確認時間 × 門檻（ATR%>2 的日子；.75/.5 ‖ .75/1.5）')
for k in (530,535,540,545,555,570,600):
    for th in (.1,.2,.3): m=(ap>2)&(abs(g)>th)&conf(k); print('%02d:%02d >%.1f'%(k//60,k%60,th),t1(m,k,.75,.5),'‖',t1(m,k,.75,1.5))
print('\n確認時間 × 門檻（全部日子）')
for k in (530,535,540,545,555,570,600):
    for th in (.1,.2,.3): m=(abs(g)>th)&conf(k); print('%02d:%02d >%.1f'%(k//60,k%60,th),t1(m,k,.75,.5),'‖',t1(m,k,.75,1.5))
print('\n不確認、08:46 直接進（ATR%>2）'); 
for th in (.1,.2,.3,.5): m=(ap>2)&(abs(g)>th); print('>%.1f'%th,t1(m,526,.75,.5),'‖',t1(m,526,.75,1.5))
