"""換月：線上規則用沒還原的近月價格算停損、ATR、季線。和『換月往回比例調整』的版本比：進出場差幾筆、帳戶差多少；多少筆單跨過結算日。"""
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/ver/s1')
from acct import *
import live_backtest as LB, copy
ds=sorted(T); raw={d:list(T[d]) for d in ds}
pc={ds[i]:T[ds[i-1]][3] for i in range(1,len(ds))}
f=1.; adj={}
for d in reversed(ds):
    adj[d]=[x*f for x in raw[d]]
    if d in ROLL: f*=(pc[d]+ROLL[d])/pc[d]
f_at={d:adj[d][3]/raw[d][3] for d in ds}
def build(px): return S.add_ma(swing.add_atr([{'d':d,'o':px[d][0],'h':px[d][1],'l':px[d][2],'c':px[d][3]} for d in ds]))
def run(px,st0,end,zt,zo,D1):
    tx_=build(px); LB.TX=tx_; LB.TXI={b['d']:b for b in tx_}; c=np.array([b['c'] for b in tx_]); m2=np.r_[np.full(199,np.nan),np.convolve(c,np.ones(200)/200,'valid')]; LB.LO200={b['d']:bool(m2[i]==m2[i] and b['c']<m2[i]) for i,b in enumerate(tx_)}; LB._f.clear()
    R_,tx,_=LB.rules(start=st0,end=end,ZT=zt,ZO=zo,D1=D1); return R_,tx
for seg,st0,end,zt,zo,D1 in(('new',S0,S1,ZT,ZO,DAY1),('old',O0,O1,ZTL,{},DAYL)):
    A_,ta=run(raw,st0,end,zt,zo,D1); B_,tb=run(adj,st0,end,zt,zo,D1); print('\n==',seg)
    pr('線上做法（沒還原，損益也含換月價差）',A2(A_,ta,st0)); pr('規則沒還原、損益照真的轉倉',A2(A_,ta,st0,roll=True)); pr('全部用還原價（規則＋損益）',A2(B_,tb,st0))
    a=[(t['entryDate'],t['exitDate'],t['why'][:4]) for t in A_['txL'][1]]; b=[(t['entryDate'],t['exitDate'],t['why'][:4]) for t in B_['txL'][1]]
    print('多單筆數',len(a),len(b),'｜只有線上',[x for x in a if x not in b][:12],'｜只有還原',[x for x in b if x not in a][:12])
    sd=sorted(ROLL); cr=[t for t in A_['txL'][1] if any(t['entryDate']<d<=t['exitDate'] for d in sd)]; n2=sum(sum(t['entryDate']<d<=t['exitDate'] for d in sd) for t in A_['txL'][1])
    print('多單跨過結算日的筆數',len(cr),'/',len(a),'，總共轉倉',n2,'次；換月價差（點）|中位|',np.median([abs(ROLL[d]) for d in sd if st0<=d<=end]),'最大',max((abs(ROLL[d]),d) for d in sd if st0<=d<=end),'；以 ATR 計最大',max((abs(ROLL[b_['d']])/p['atr'],b_['d']) for p,b_ in zip(ta,ta[1:]) if b_['d'] in ROLL and b_['d']>=st0 and p['atr']))
    ps=[r for r in A_['runs'] if any(r['entryDate']<d<=(r['exitDate'] or '9999') for d in sd)]; print('放空跨過結算日',len(ps),'/',len(A_['runs']))
