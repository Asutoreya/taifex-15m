"""定案：A 早盤跳空 10 點確認順勢（當沖）＋ B 60 分K KD 衝過 80／跌破 20 順勢（只在 ATR ≤ 指數 2%）。ATR 用頁面上的 20 日。"""
import os; os.environ.setdefault('ATRN','20')
from kd2 import *
from comb import gapsig
APD=(A/PC*100)
def sysv(fl=True,ka=600,th=.2,sa=.75,ta=1.5,sb=.75,tb=.5,use='AB',bcap=2.,acap=99.,delay=0,hi=80,b=B60,K=K60,hb=1,**k):
    """A＝新跳空 >th ATR、ka 分鐘時還在開盤價同一側 → 順勢到 13:44；B＝60分K K 值衝過 hi／跌破 100-hi（ATR% ≤ bcap 才做）"""
    kb=kd2(hi,100-hi,b,K,True,hb,True); ga=gapsig(th,ka); P=[]
    if 'B' in use: m=APD[DAY[kb[0]]]<=bcap; P.append((kb[0][m]+delay,kb[1][m],kb[2][m],np.full(m.sum(),sb),np.full(m.sum(),tb)))
    if 'A' in use: m=APD[DAY[ga[0]]]<=acap; P.append((ga[0][m]+delay,ga[1][m],ga[2][m],np.full(m.sum(),sa),np.full(m.sum(),ta)))
    i,s,e,sl,tp=[np.concatenate(q) for q in zip(*P)]; ok=(i<N)&(e>i); i,s,e,sl,tp=[q[ok] for q in (i,s,e,sl,tp)]
    f,kn=flat_at(i); m=(f&kn) if fl else np.ones(len(i),bool); i,s,e,sl,tp=[q[m] for q in (i,s,e,sl,tp)]; e=force(i,e) if fl else e; ok=(e>i)&np.isfinite(A[DAY[i]]); i,s,e,sl,tp=[q[ok] for q in (i,s,e,sl,tp)]; a=A[DAY[i]]; return run(i,s,sl*a,tp*a,e,**k)
if __name__=='__main__':
    def two(nm,**k): print('%-30s'%nm,'空手',desc(sysv(True,**k),BL[1:]),'‖ 全部',desc(sysv(False,**k)))
    two('v1：A 09:05>.1＋B 不限波動',ka=545,th=.1,bcap=99)
    two('A 09:05>.1＋B 限 ATR≤2%',ka=545,th=.1)
    for ka,t in ((570,'09:30'),(600,'10:00'),(630,'10:30')):
        for th in (.1,.15,.2,.3): two(f'A {t}>{th}＋B 限 ATR≤2%',ka=ka,th=th)
    for th in (.1,.15,.2): two(f'只有 A 10:00>{th}',use='A',th=th)
    two('只有 B 限 ATR≤2%',use='B')
    print('\nA 10:00 >.2：停損停利')
    for sa in (.35,.5,.75,1.):
        for ta in (.5,.75,1.,1.5,0): two(f'只有 A 停損{sa} 停利{ta or "無"}',use='A',sa=sa,ta=ta)
    print('\n波動分組：只有 A 10:00>.2')
    for fl in (True,False):
        R=sysv(fl,use='A'); ap=APD[DAY[R[:,0].astype(int)]]
        for lo,hi in ((0,1),(1,1.5),(1.5,2),(2,9),(2.5,9)): m=(ap>=lo)&(ap<hi); print('  空手' if fl else '  全部','ATR%% %.1f~%.1f'%(lo,hi),desc(R[m]) if m.sum()>8 else m.sum())
