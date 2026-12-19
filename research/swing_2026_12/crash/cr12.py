"""只把「加大多出來的那一份」設緊停損：碰到就減回 1 倍，原本的部位照 2ATR／3ATR。"""
import sys, inspect, itertools, os; sys.path.insert(0,'/home/claude/work/st')
from live_backtest import *
import live_backtest as LB, signals as SG, swing as SW, usmkt
_c=os.getcwd(); os.chdir('/home/claude/work/st'); from zvar import zc; os.chdir(_c)
import foreign, opt_foreign
print('=====')
src=inspect.getsource(SG.simulate)
anchor='        if pos:\n            hit = b["l"] <= pos["stop"]'
assert anchor in src
cut='''        if pos and CUT and pos.get("size", 1.0) > 1 and not pos.get("cut"):
            cs = pos["entry"] - side * CUT[0] * pos["atr0"]
            if CUT[1]:
                cs = max(cs, pos["ext"] - CUT[1] * bars[j - 1]["atr"])
            if b["l"] <= cs and not b["l"] <= pos["stop"]:
                cx = min(cs, b["o"]); swing.mark(pos, cx); a0 = swing.eff_lev(pos, cx)
                pos["n"] = min(pos["n"], pos["eq"] * pos["lev"] / cx); pos["cut"] = b["d"]
                pos.setdefault("adds", []).append({"date": b["d"], "px": round(cx, 2), "kind": "cut", "from": round(a0, 2), "to": round(swing.eff_lev(pos, cx), 2)})
'''
src=src.replace(anchor,cut+anchor,1); exec(src,SG.__dict__)
SW.target_lev=lambda pos: pos["lev"]*(1.0 if pos.get("top") or pos.get("cut") else pos.get("size",1.0))
asrc=inspect.getsource(LB.account)
a1="tg=full*(1. if cur.get('top') and cur['top']['date']<=d and top else cur['size'])"
assert a1 in asrc
asrc=asrc.replace(a1,"tg=full*(1. if (cur.get('top') and cur['top']['date']<=d and top) or any(x['kind']=='cut' and x['date']<=d for x in cur.get('adds',[])) else cur['size'])",1)
a2="        # 盤中停損／收盤\n"
assert a2 in asrc
asrc=asrc.replace(a2,'''        if cur and cur['exitDate']!=d:
            for a in cur.get('adds',[]):
                if a['date']==d and a['kind']=='cut':
                    cx=a['px']; eq+=q*mult*(cx-o)+e2*2*(cx/o-1); e2*=1+2*(cx/o-1)
                    n2,m2=buy(cur['lev']/cur['size'],cx); n2=min(n2,q); m2=min(m2,e2)
                    eq-=(q-n2)*cost*mult+(e2-m2)*.0015; q,e2=n2,m2; eq-=q*mult*(cx-o)
'''+a2,1)
exec(asrc,LB.__dict__)
M=10*36915/10700
fr=foreign.load(R+'data/foreign.csv'); orr=opt_foreign.load(R+'data/opt_foreign.csv')
def nb():
    out=[]
    for l,w,a,b in itertools.product((4,5,6),(40,60,90),(1.25,1.5,1.75),(-1.25,-1.5,-1.75)):
        sc=lambda z:{d:(v*1.5/a if v>0 else v*1.5/-b) for d,v in z.items()}
        Q,t2,_=rules(end='2026-12-17',ZT=sc(zc(fr,l,w)),ZO=sc(zc(orr,l,w))); out.append(st(LB.account(Q,t2,mult=M)))
    return out
def per(v,a,b):
    w=[x for x in v if a<=x[0]<=b]; b0=[x for x in v if x[0]<a]; b0=b0[-1][1] if b0 else 1.
    return st([(x[0],x[1]/b0) for x in w])
for lab,c in [('現在（不減回）',None),('跌到進場 −1ATR 減回 1 倍',(1,0)),('跌到進場 −1.5ATR 減回',(1.5,0)),('−1ATR，之後跟著最高 −2ATR',(1,2))]:
    SG.CUT=c; R_,tx,_=rules(end='2026-12-17'); v=LB.account(R_,tx,mult=M); s=st(v); s8=st(LB.account(R_,tx,mult=M,cap=8e4))
    a=per(v,'2018-01-01','2021-12-31'); b=per(v,'2022-01-01','2026-12-31')
    bt=[t for t in R_['txL'][1] if t['size']>1]; cuts=[(t['entryDate'][2:],t['pct']) for t in bt if any(x['kind']=='cut' for x in t['adds'])]
    n=nb(); q=lambda k,p:np.percentile([x[k] for x in n],p)
    print(f"{lab:22s}｜40萬 {s['fin']:6.0f}萬 年化 {s['cagr']:5.1f}% Sh {s['sh']:.2f} 回檔 {s['dd']:5.1f}%｜8萬 {s8['fin']/5:5.0f}萬｜前段 {a['cagr']:.1f}%/{a['dd']:.1f}% 後段 {b['cagr']:.1f}%/{b['dd']:.1f}%")
    print(f"   81 組：年化中位 {q('cagr',50):5.1f}% Sharpe 中位 {q('sh',50):.2f} 回檔中位 {q('dd',50):5.1f}% 最差 5% {q('dd',5):5.1f}%｜減回的單 {cuts}")
