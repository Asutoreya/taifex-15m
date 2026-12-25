"""美股後段大走勢之後，標普／那指／羅素／日經／澳洲的 24 小時報價在『台北 08:45→10:00』會不會自己拉回（2005～2020/5，毛利，單位＝各自的日 ATR 近似）。
會 → 台指早上拉回只是跟著美股期貨；不會 → 是台指夜盤自己過頭。"""
from rev3 import *
import sys
def run(sym):
    t,c=raw(sym); D=pd.bdate_range('2005-01-03','2020-05-15'); ny=lambda h:at(t,c,D,h,'America/New_York',45); q={h:ny(h) for h in (570,660,960)}; cl=q[960]; h=pd.Series(abs(cl/lag(cl)-1)).rolling(20).mean().shift(1).values*1.45
    T=D+pd.offsets.Day(1); tp=lambda m:at(t,c,T,m,'Asia/Taipei',60); p0,p1,p2,p3=tp(525),tp(585),tp(600),tp(630); out=[]
    for k in (570,660):
        L=(cl/q[k]-1)/h
        for th in (.35,.5,.8):
            m=np.isfinite(L)&(abs(L)>th)&np.isfinite(p0)&np.isfinite(p2); s=-np.sign(L[m]); y=T.year.values[m]; b=below_(T[m]); r=lambda p:s*(p[m]/p0[m]-1)/h[m]
            out.append('%s 紐約%d:%02d→16:00 >%.2f 到09:45 %s｜到10:00 %s｜到10:30 %s｜台股季線下 10:00 %s｜2017/5後 %s'%(sym,k//60,k%60,th,f(r(p1)),f(r(p2)),f(r(p3)[np.isfinite(r(p3))]),f(r(p2)[b]),f(r(p2)[(T[m]>=pd.Timestamp('2017-05-16'))])))
    print('\n'.join(out),flush=True)
from hedge1 import below
B_=below.astype(float); below_=lambda ix:B_.reindex(ix,method='ffill').fillna(0).values==1
if __name__=='__main__': run(sys.argv[1])
