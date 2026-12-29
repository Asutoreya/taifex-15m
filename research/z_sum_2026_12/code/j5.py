"""低於 100 萬（1.5 倍）那份：補強①每次加大前後的實際槓桿。"""
from f1 import *
b=nxt(np.nan_to_num(zroll(z,5),nan=-99)>=7.5)
for small in(False,True):
    R0=rules(end=E_,small=small); v=run2(R0,small,b); L=R0[0]['txL'][1]; print('small',small,len(G['LOGB']))
    for x in G['LOGB']:
        t=next(t for t in L if t['entryDate']<=x[0]<=(t['exitDate'] or '9')); print('  ',x[0],'加前 %.2f 加後 %.2f（%.2f 倍）'%(x[1],x[2],x[2]/x[1]),'size',t['size'],'離停損%',x[3],'加後碰停損賠 %.1f%%'%(x[2]*x[3]))
