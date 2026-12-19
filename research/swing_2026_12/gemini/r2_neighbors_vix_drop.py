"""第二輪 4、5（真實訊號）：81 組 × VIX 加大 ×1.0／×1.25／×1.5；拿掉 2026/3 那段；4～7 天；暫停線在真實訊號會不會誤停。"""
import sys, itertools, os, pickle, time; sys.path.insert(0,'/home/claude/work/st')
from live_backtest import *
import live_backtest as LB, usmkt
_c=os.getcwd(); os.chdir('/home/claude/work/st'); from zvar import zc; os.chdir(_c)
import foreign, opt_foreign
print('=====')
M=10*36915/10700; t0=time.time()
fr=foreign.load(R+'data/foreign.csv'); orr=opt_foreign.load(R+'data/opt_foreign.csv')
ZC={}
def z(l,w):
    if (l,w) not in ZC: ZC[(l,w)]=(zc(fr,l,w),zc(orr,l,w))
    return ZC[(l,w)]
def sc(zz,a,b): return {d:(v*1.5/a if v>0 else v*1.5/-b) for d,v in zz.items()}
CUT=('2026-03-09','2026-03-31')
def drop(Q):
    q=dict(Q); q['txL']=(Q['txL'][0],[t for t in Q['txL'][1] if not (CUT[0]<=t['entryDate']<=CUT[1])]); return q
def summ(v):
    e=np.array([x[1] for x in v]); yrs=len(e)/252; dd=(e/np.maximum.accumulate(e)-1).min()
    r=np.diff(np.log(e)); sh=r.mean()/r.std()*np.sqrt(252); cg=e[-1]**(1/yrs)-1
    return dict(cagr=cg*100,dd=dd*100,sh=sh,cal=cg/-dd)
OUT={}
for vm in (1.0,1.25,1.5):
    usmkt.VIX_MULT=vm; LB._f.clear(); res=[]
    for l,w,a,b in itertools.product((4,5,6),(40,60,90),(1.25,1.5,1.75),(-1.25,-1.5,-1.75)):
        zt,zo=z(l,w); Q,t2,_=rules(end=END,ZT=sc(zt,a,b),ZO=sc(zo,a,b))
        v=account(Q,t2,mult=M); vd=account(drop(Q),t2,mult=M)
        Qc,tc,_=rules(end='2026-03-06',ZT=sc(zt,a,b),ZO=sc(zo,a,b)); vc=account(Qc,tc,mult=M)
        ts=Q['txL'][1]
        res.append(dict(k=(l,w,a,b),full=summ(v),drop=summ(vd),cut=summ(vc),
            tr=[(t['entryDate'],t['exitDate'],t['wR'],t.get('size',1),t['entryWhy']) for t in ts],
            eq=[(x[0],x[1]) for x in v]))
    OUT[vm]=res; print(f'VIX ×{vm} 完成 {time.time()-t0:.0f}s',flush=True)
# 4～7 天（其他參數主參數）
DAYS={}
for vm in (1.0,1.5):
    usmkt.VIX_MULT=vm; LB._f.clear()
    for l in (4,5,6,7):
        zt,zo=z(l,60); Q,t2,_=rules(end=END,ZT=zt,ZO=zo)
        Qc,tc,_=rules(end='2026-03-06',ZT=zt,ZO=zo)
        DAYS[(vm,l)]=dict(full=summ(account(Q,t2,mult=M)),drop=summ(account(drop(Q),t2,mult=M)),cut=summ(account(Qc,tc,mult=M)),
                          dropped=[(t['entryDate'],round(t['wR'],2)) for t in Q['txL'][1] if CUT[0]<=t['entryDate']<=CUT[1]])
usmkt.VIX_MULT=1.5; LB._f.clear()
pickle.dump((OUT,DAYS),open('/tmp/s5.pkl','wb')); print('done',time.time()-t0)
