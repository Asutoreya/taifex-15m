"""−47% 是怎麼來的：81 組鄰近參數各自最大回檔發生在哪；主參數的區塊重抽。"""
import sys, itertools, os; sys.path.insert(0,'/home/claude/work/st')
from live_backtest import *
_c=os.getcwd(); os.chdir('/home/claude/work/st'); from zvar import zc; os.chdir(_c)
import foreign, opt_foreign, usmkt, live_backtest as LB
print('=====')
M=10*36915/10700
fr=foreign.load(R+'data/foreign.csv'); orr=opt_foreign.load(R+'data/opt_foreign.csv')
def ddinfo(v):
    e=np.array([x[1] for x in v]); pk=np.maximum.accumulate(e); dd=e/pk-1; k=int(np.argmin(dd)); p=int(np.argmax(e[:k+1]))
    return dd[k]*100, v[p][0], v[k][0]
rows=[]
for boost in (25.,999.):
    usmkt.VIX_BOOST=boost; LB._f.clear(); out=[]
    for l,w,a,b in itertools.product((4,5,6),(40,60,90),(1.25,1.5,1.75),(-1.25,-1.5,-1.75)):
        sc=lambda z:{d:(v*1.5/a if v>0 else v*1.5/-b) for d,v in z.items()}
        Q,t2,_=rules(end='2026-12-17',ZT=sc(zc(fr,l,w)),ZO=sc(zc(orr,l,w))); v=account(Q,t2,mult=M); out.append((ddinfo(v),st(v),(l,w,a,b)))
    rows.append(out)
    d=np.array([x[0][0] for x in out])
    print('VIX 加大' if boost<99 else '不加大', '回檔分位 5/10/25/50/75%:',np.round(np.percentile(d,[5,10,25,50,75]),1),' 超過 −40% 的組數',int((d<=-40).sum()))
    from collections import Counter
    print('   最大回檔發生的時期（起點年-月）:',Counter(x[0][1][:7] for x in out).most_common(6))
    for x in sorted(out)[:6]: print('   ',round(x[0][0],1),x[0][1],'→',x[0][2],'參數',x[2],'年化',round(x[1]['cagr'],1))
usmkt.VIX_BOOST=25.; LB._f.clear()
R_,tx,_=rules(end='2026-12-17'); v=account(R_,tx,mult=M); e=np.array([1.]+[x[1] for x in v]); r=e[1:]/e[:-1]-1
rng=np.random.default_rng(1); n=len(r); res=[]
for _ in range(2000):
    idx=np.concatenate([np.arange(s,s+20) for s in rng.integers(0,n-20,n//20+1)])[:n]; p=np.cumprod(1+r[idx]); res.append((p/np.maximum.accumulate(p)-1).min()*100)
print('主參數（5 天）每 20 天一塊重抽 8 年：最大回檔分位 5/25/50%:',np.round(np.percentile(res,[5,25,50]),1))
# 單日最大跌幅（帳戶）
k=np.argsort(r)[:5]; print('帳戶單日最大跌幅:',[(v[i][0],round(r[i]*100,1)) for i in k])
