from v2 import *
# A 的定義裡，2017/5/15 前沒有夜盤：跳空＝昨天 13:45 收盤 → 08:45；之後＝05:00 → 08:45。分開看
R=sysv(False,use='A'); d=DAY[R[:,0].astype(int)]; m=np.isfinite(nC[d]); print('有夜盤之後（2017/5～）',desc(R[m],[(2017,2019),(2020,2022),(2023,2026)])); print('沒有夜盤（2011～2017/5）',desc(R[~m],[(2011,2012),(2013,2014),(2015,2017)]))
RF=sysv(True,use='A'); d=DAY[RF[:,0].astype(int)]; m=np.isfinite(nC[d]); print('空手 有夜盤',desc(RF[m],[(2017,2019),(2020,2022),(2023,2026)])); print('空手 沒有夜盤',desc(RF[~m],[(2015,2017)]))
print('不是空手（規則有部位）時做 A',end=' '); R=sysv(False,use='A'); i=R[:,0].astype(int); f,k=flat_at(i); print(desc(R[k&~f],BL[1:]))
print('不是空手時做 B',end=' '); R=sysv(False,use='B'); i=R[:,0].astype(int); f,k=flat_at(i); print(desc(R[k&~f],BL[1:]))
