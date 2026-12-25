"""暫停線要不要跟著小帳戶加大走（2026-12-25）。全部用線上程式（signals.run_rules、settle8、simulate(small)、rule_equity）算。
真實訊號：81 組鄰近參數 2018/8～2026/12；假訊號（外資訊號沒用的世界）：60 條 2000～2026。
看：帳戶（標準／1.5 倍）碰到 −25%／−35% 的次數、第一次碰到時另一份帳戶掉多少。"""
import sys,os; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','regime'))
from base import *
import itertools,pickle
swing.SMALL_FROM='1990-01-01'
def paths(tx,es,z,o,fl,D1,start):
    """(日期, 標準, 1.5 倍)：兩份都含行情差 0.8。"""
    S.LIVE_START=S.RULE_START=start; Q=S.run_rules(tx,SX_,z,o,{},fl,D1); v,L=S.settle8(tx,Q,es); cut=lambda d:S.cut_at(v,d); S.LIVE_START=start
    s=S.simulate(tx,Q['evL'],+1,start=start,sizes=Q['sizes'],topup=True,add=True,small=True,cut=cut); a,b=[],[]
    S.rule_equity(tx,L,Q['runs'],Q['txS'],es,cut=cut,path=a); S.rule_equity(tx,s,Q['runs'],Q['txS'],es,small=True,cut=cut,path=b)
    return [x[0] for x in a],np.array([x[1] for x in a]),np.array([x[1] for x in b])
SX_=[b for b in swing.add_atr([{'d':d,'o':SOX[d][0],'h':SOX[d][1],'l':SOX[d][2],'c':SOX[d][3]} for d in sorted(SOX)])]
dd=lambda v:v/np.maximum.accumulate(np.r_[1.,v])[1:]-1
NB=list(itertools.product((4,5,6),(40,60,90),(1.25,1.5,1.75),(-1.25,-1.5,-1.75)))
def nb(p):
    z,o=(ZT,ZO) if p is None else zz(p); return p,paths([b for b in T2 if b['d']<='2026-12-24'],ES,z,o,FL,DAY1,S0)
def fk(seed,start='2000-01-04',blk=40):
    rng=np.random.default_rng(seed); pick=[]
    while len(pick)<len(FN): s=rng.integers(0,len(CAL)-blk); pick+=CAL[s:s+blk]
    m=dict(zip(FN,pick)); g=lambda Z:{d:Z[q] for d,q in m.items() if q in Z}; return paths(TXS,ESL,g(ZT),g(ZO),FLL,g(DAY1),start)
if __name__=='__main__':
    from multiprocessing import Pool
    with Pool(2) as P: N=P.map(nb,[None]+NB,chunksize=3); F=P.map(fk,range(60),chunksize=3)
    pickle.dump((N,F),open('/tmp/pause_small.pkl','wb'))
    st=lambda v:((v[-1]**(252/len(v))-1)*100,dd(v).min()*100)
    for nm,i in(('標準倍數',1),('1.5 倍',2)):
        a,b=st(N[0][1][i]); x=np.array([st(q[1][i]) for q in N[1:]]); print(nm,'現在的參數：年化%.1f 回檔%.1f｜81 組：年化中位%.0f 回檔中位%.1f 最差5%% %.1f 最差%.1f；碰到 −25%%：%d 組、−35%%：%d 組'%(a,b,np.median(x[:,0]),np.median(x[:,1]),np.percentile(x[:,1],5),x[:,1].min(),(x[:,1]<=-25).sum(),(x[:,1]<=-35).sum()))
    H=[(q[1],q[2]) for q in F]
    def first(line,i,j,step=63,h=99999):
        """每季開一個帳戶：第 i 份第一次碰到 line 時，另一份 j 掉多少；h 天內碰到的比例。"""
        out=[];hit={252:0,756:0,1260:0};n={252:0,756:0,1260:0}
        for q in H:
            for s in range(0,len(q[0])-252,step):
                a=q[i][s:]/(q[i][s-1] if s else 1.); b=q[j][s:]/(q[j][s-1] if s else 1.); k=np.flatnonzero(dd(a)<=line)
                for T_ in hit:
                    if len(a)>=T_: n[T_]+=1; hit[T_]+=bool(len(k) and k[0]<T_)
                if len(k): out.append((dd(b)[k[0]]*100,k[0]))
        out=np.array(out); return '另一份那時掉 中位%.0f%%（5～95 分位 %.0f～%.0f%%）；1／3／5 年內碰到 %.0f／%.0f／%.0f%%'%(np.median(out[:,0]),*np.percentile(out[:,0],[5,95]),*[hit[t]/n[t]*100 for t in hit])
    print('訊號沒用的世界（每季開一個帳戶）'); print('  標準帳戶碰到 −35% 時，1.5 倍帳戶：',first(-.35,0,1)); print('  1.5 倍帳戶碰到 −35% 時，標準帳戶：',first(-.35,1,0)); print('  1.5 倍帳戶碰到 −25% 時，標準帳戶：',first(-.25,1,0)); print('  標準帳戶碰到 −25% 時，1.5 倍帳戶：',first(-.25,0,1)); print('  1.5 倍帳戶碰到 −50% ：',first(-.5,1,0))
