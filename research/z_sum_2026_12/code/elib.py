"""進場時機：訊號出來後不一定隔天開盤就買，由 POL（每天開盤問一次）決定。其他（停損、補倉、放空、0050）全照線上引擎。
new＝2018/8～2026/12/23 真實外資期貨＋選擇權；old＝2004/8～2018/8 用外資現貨買賣超的 z 代替；fake＝2004～2026 真行情、假外資訊號。"""
import sys, os, inspect
os.environ.setdefault('OLDF','/tmp/w/old')
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','regime'))
from base import *
import pandas as pd
_s=pd.read_csv(W+'fm_spot/fm_spot_inst.csv'); _s=_s[_s.name.str.contains('Foreign')]; _s['net']=_s.buy-_s.sell; FS=_s.groupby('date').net.sum().sort_index()
def zspot(look=5,win=60):
    s=FS.rolling(look).sum().dropna(); sd=s.rolling(win).std(ddof=0).shift(1); return (s/sd).dropna().round(2).to_dict()
OLDS,OLDE='2004-08-02','2018-08-08'; _z={}
def zold(p):
    l,w,a,b=p
    if (l,w) not in _z: _z[(l,w)]=zspot(l,w)
    return {d:(v*1.5/a if v>0 else v*1.5/-b) for d,v in _z[(l,w)].items()}
TN=[b for b in T2 if b['d']<=END]; TO=[b for b in TXS if b['d']<=OLDE]; TL=[b for b in TXS if b['d']<=END]
P0=(5,60,1.5,-1.5); NB80=[p for p in NB if p!=P0]
def fakez(seed,blk=40):
    rng=np.random.default_rng(seed); pick=[]
    while len(pick)<len(FN): s=rng.integers(0,len(CAL)-blk); pick+=CAL[s:s+blk]
    m=dict(zip(FN,pick)); g=lambda Z:{d:Z[q] for d,q in m.items() if q in Z}; return g(ZT),g(ZO),g(DAY1)
def inputs(seg,p=P0):
    if seg=='new': z,o=(ZT,ZO) if p==P0 else zz(p); return TN,ES,z,o,FL,DAY1,S0
    if seg=='old': return TO,ESL,zold(p),{},FLL,None,OLDS
    z,o,d=fakez(p); return TL,ESL,z,o,FLL,d,'2004-01-05'
POL=None; LOG=[]      # POL(bars, j, j0, sd, z)→True 今天開盤進、False 再等、None 放棄；z(日期)＝(期貨 z, 選擇權 z)
_st={}; _Z=None
def _gate(bars,j,events,pos,side):
    ev=events.get(j,[])
    if side<0 or POL is None: return ev
    if any(e[0]=='exit' for e in ev) or pos: _st.clear()
    en=[e for e in ev if e[0]=='enter']
    if pos: return []
    if en and not _st: _st.update(j0=j,e=en[0])
    if not _st: return []
    r=POL(bars,j,_st['j0'],_st['e'][2],_Z)
    if r is None: _st.clear(); return []
    if r: e=_st['e']; LOG.append((bars[_st['j0']]['d'],bars[j]['d'],j-_st['j0'])); _st.clear(); return [e]
    return []
S._gate=_gate
src=inspect.getsource(S.simulate); a='''        for kind, why, sd in events.get(j, []):
            if kind == "enter"'''; assert src.count(a)==1
src=src.replace(a,'''        for kind, why, sd in _gate(bars, j, events, pos, side):
            if kind == "enter"'''); exec(compile(src,'sim','exec'),S.__dict__)
def go(seg,p=P0,pol=None):
    global POL,_Z
    tx,es,z,o,fl,D1,st=inputs(seg,p); _Z=lambda d:(z.get(d,0.),o.get(d,0.)); POL=pol; _st.clear(); LOG.clear()
    try: R_=HL.run(tx,z,o,fl,D1,st)
    finally: POL=None
    r=HL.rets(HL.equity(tx,R_,es,st)); return np.array([r[d] for d in sorted(r)]),R_
def met(r): return cagr(r),sh(r),mdd(r)
