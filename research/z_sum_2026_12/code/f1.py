"""40 萬台灣帳戶、整數口、含成本、線上完整規則（美國散戶放空、行情差 0.8 都開）：置換和補強。"""
from acct40 import *
import acct40
from zs import zroll
E_='2026-12-28'; D=[b['d'] for b in TN]; IX={d:i for i,d in enumerate(D)}; z=np.array([ZT.get(d,np.nan) for d in D]); zo=np.array([ZO.get(d,np.nan) for d in D])
src=inspect.getsource(LB.account)
_s2=acct40._s; a_='w=path.get(d,0.)*sw;'; assert _s2.count(a_)==1
exec(compile(_s2.replace(a_,'w=path.get(d,0.)*sw*EMX.get(d,1.);'),'acctb','exec'),G); G['EMX']={}; acct40.account_b=G['account_b']
def run2(R,small,bst=(),mul=1.5,block=()):
    G.update(BST=set(bst),MUL=mul,HALF=False,CAP=3.,CAPS=3.75,EMX={d:0. for d in block}); G['LOGB'].clear(); return G['account_b'](R[0],R[1],mult=M,retail=True)
nxt=lambda b:{D[i+1] for i in np.flatnonzero(b) if i+1<len(D)}
def sumz(N,a,exN=None,b=None,opt=True):
    """進場：總和≥a；出場：總和≤−b（exN 天）或 None＝單日 z≤−1.5。做成假的 z 給線上程式。"""
    S_=zroll(z,N); So=zroll(zo,N); X=(zroll(z,exN)<=-b) if exN else z<=-1.5
    f={d:(-1.5 if X[i] else 1.5 if S_[i]>=a else 0.) for d,i in IX.items() if S_[i]==S_[i]}; o={d:(1.5 if So[i]>=a else 0.) for d,i in IX.items() if So[i]==So[i]} if opt else {}
    return f,o
if __name__=='__main__':
    y=lambda v:' '.join(f"{Y[2:]}:{(np.array([x[1] for x in v if x[0][:4]==Y])[-1]/([1.]+[x[1] for x in v if x[0][:4]<Y])[-1]-1)*100:.0f}" for Y in sorted({x[0][:4] for x in v}))
    b8=nxt(np.nan_to_num(zroll(z,8),nan=-99)>=6); b5=nxt(np.nan_to_num(zroll(z,5),nan=-99)>=7.5); b15=nxt(np.nan_to_num(zroll(z,15),nan=-99)>=7.5); z3=nxt(np.nan_to_num(z,nan=-99)>=3)
    k8=nxt(np.nan_to_num(zroll(z,8)+zroll(zo,8),nan=99)<=-8); k6=nxt(np.nan_to_num(zroll(z,6)+zroll(zo,6),nan=99)<=-6); k10=nxt(np.nan_to_num(zroll(z,10)+zroll(zo,10),nan=99)<=-10)
    for small in(False,True):
        print('==','低於 100 萬那份（1.5 倍，全期都用）' if small else '標準倍數'); R0=rules(end=E_,small=small); v=run2(R0,small); line('現行',v); print('      ',y(v))
        for lab,b,k in(('加大：8 天總和≥6',b8,()),('加大：5 天總和≥7.5',b5,()),('加大：15 天總和≥7.5',b15,()),('加大：單日 z≥3（上次研究）',z3,()),('不抱 0050：兩個 z 6 天總和≤−6',(),k6),('不抱 0050：8 天≤−8',(),k8),('不抱 0050：10 天≤−10',(),k10),('8 天加大＋8 天不抱 0050',b8,k8)):
            v=run2(R0,small,b,block=k); line(lab,v); print('      ',y(v),'加大',len(G['LOGB']),'次')
        for lab,a in(('換進場：3 天總和≥3，出場單日 z',(3,3)),('換進場：4 天總和≥3，出場單日 z',(4,3)),('換進場：5 天總和≥5，出場單日 z',(5,5)),('進出場都換：3 天 ±3',(3,3,3,3)),('進出場都換：3 天 ±4.5',(3,4.5,3,4.5)),('進出場都換：5 天 ±5',(5,5,5,5)),('進出場都換：5 天 ±7.5',(5,7.5,5,7.5)),('進出場都換：10 天 ±8',(10,8,10,8)),('進出場都換：20 天 ±8',(20,8,20,8))):
            f,o=sumz(*a); R=rules(end=E_,small=small,ZT=f,ZO=o); v=run2(R,small); line(lab+f" {len(R[0]['txL'][1])}筆",v); print('      ',y(v))
