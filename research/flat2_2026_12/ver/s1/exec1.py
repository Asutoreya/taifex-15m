"""回測 vs 實際：08:45 開盤那筆改成 08:46～09:15 的價格、停損滑價 0.1／0.2 ATR、換月價差不算損益 → 整個帳戶。"""
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/ver/s1')
from acct import *
z=np.load(S_+'w/tech/tx1m.npz',allow_pickle=True); dt_=[str(x) for x in z['dates']]; m=z['ses']==1
P={}
import pandas as pd
D_=pd.DataFrame(dict(d=z['day'][m],k=z['key'][m],o=z['o'][m])); W_=D_.pivot(index='d',columns='k',values='o'); W_=W_.reindex(columns=range(526,826)).ffill(axis=1)
OP=W_.values; IX={dt_[i]:j for j,i in enumerate(W_.index)}
def ratio(k):
    def f(d,kind):
        j=IX.get(d)
        if j is None or not np.isfinite(OP[j,0]) or not np.isfinite(OP[j,k]): return 1.
        return OP[j,k]/OP[j,0]
    return f
if __name__=='__main__':
    for seg in('new','old'):
        R_,tx,st0=bt(seg); print('\n==',seg); base=pr('基準（08:45 開盤價）',A2(R_,tx,st0))
        ds=[t['entryDate'] for t in R_['txL'][1]]+[t['exitDate'] for t in R_['txL'][1] if '停損' not in t['why']]; print('  1 分K 對得到的開盤日',sum(d in IX for d in ds),'/',len(ds))
        for k in (1,2,3,4,5,10,15,30): pr(f'全部開盤單改成 08:45+{k} 分那一刻的價格',A2(R_,tx,st0,xo=ratio(k)))
        for k in (1,5,15):
            f=ratio(k); pr(f'只有多單進場／補口數晚 {k} 分',A2(R_,tx,st0,xo=lambda d,kd:f(d,kd) if kd in('in','add') else 1.)); pr(f'只有出場＋反手放空晚 {k} 分',A2(R_,tx,st0,xo=lambda d,kd:f(d,kd) if kd in('out','pin') else 1.)); pr(f'只有空單回補晚 {k} 分',A2(R_,tx,st0,xo=lambda d,kd:f(d,kd) if kd=='pout' else 1.))
        for sl in (.1,.2,.5): pr(f'停損滑價 {sl} ATR',A2(R_,tx,st0,slip=sl))
        pr('換月價差不算損益（真的轉倉）',A2(R_,tx,st0,roll=True)); pr('換月＋晚 5 分＋停損滑價 0.1＋成本 ×2',A2(R_,tx,st0,roll=True,xo=ratio(5),slip=.1,cost=4.)); pr('換月＋晚 1 分＋停損滑價 0.2＋成本 ×2',A2(R_,tx,st0,roll=True,xo=ratio(1),slip=.2,cost=4.))
