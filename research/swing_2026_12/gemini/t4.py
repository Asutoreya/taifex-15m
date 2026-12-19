import os, sys
"""改善方案：長期趨勢濾網（200 日線）、總槓桿上限 3 倍，真實訊號（主參數＋81 組）與假訊號壓測一起看。"""
import sys, itertools, os; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'))
exec(open('t3.py').read().split("# 參考：")[0].replace("print('=====')",""))
_c=os.getcwd(); os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..')); from zvar import zc; os.chdir(_c)
import foreign, opt_foreign, importlib
print('=====')
M=10*36915/10700
fr=foreign.load(R+'data/foreign.csv'); orr=opt_foreign.load(R+'data/opt_foreign.csv')
def ma200(bars):
    c=np.array([b['c'] for b in bars]); m=np.r_[np.full(199,np.nan),np.convolve(c,np.ones(200)/200,'valid')]
    return {b['d']:(b['c'],m[i]) for i,b in enumerate(bars)}
TR={'real':ma200(LB.TX),'fake':ma200(TXS)}
def wrap(base,which,mode,cap=None):
    t=TR[which]
    def f(d):
        x=dict(base(d)); c,m=t.get(d,(None,np.nan))
        if mode and not x['skip'] and c is not None and not np.isnan(m) and c<m:
            if mode=='half': x['size']=min(x['size'],.5); x['half']=x['size']<1; x['boost']=False
            elif mode=='skip': x['skip']=True; x['size']=0.
        if cap and x['size']>1: x['size']=cap
        return x
    return f
VAR=[('現在',None,None),('台指在 200 日線下：最多半倉',  'half',None),('台指在 200 日線下：不進場','skip',None),('VIX 加大改 ×1.25','',1.25)]
def real(mode,cap):
    out=[]
    for l,w,a,b in itertools.product((4,5,6),(40,60,90),(1.25,1.5,1.75),(-1.25,-1.5,-1.75)):
        sc=lambda z:{d:(v*1.5/a if v>0 else v*1.5/-b) for d,v in z.items()}
        Q,t2,_=rules(end=END,f=wrap(filt,'real',mode,cap),ZT=sc(zc(fr,l,w)),ZO=sc(zc(orr,l,w))); out.append(st(account(Q,t2,mult=M)))
    Q,t2,_=rules(end=END,f=wrap(filt,'real',mode,cap)); m=st(account(Q,t2,mult=M)); m8=st(account(Q,t2,mult=M,cap=8e4))
    return m,m8,out
def fakerun(mode,cap,N=60):
    res=[]
    for s in range(N):
        SG.LIVE_START=START; R_=SG.run_rules(TXS,LB.SX,fake(s),{},{},wrap(mkf(True,True),'fake',mode,cap))
        v=account(R_,TXS,cap=4e6,mult=10.,start=START); e=np.array([x[1] for x in v])
        res.append(((e/np.maximum.accumulate(e)-1).min()*100,[wdd(v,a,b) for _,a,b in WIN]))
    return res
for lab,mode,cap in VAR:
    LB._f.clear()
    # 假訊號會改到 LB.e0／ES／E2（t3 開頭），真實訊號要用原本的
    import pickle
    m,m8,nb=real(mode,cap) if False else (None,None,None)
for lab,mode,cap in VAR:
    fk=fakerun(mode,cap); dd=np.array([x[0] for x in fk]); W=np.array([x[1] for x in fk])
    print(f"{lab}｜假訊號 1998～2026：全期回檔中位 {np.median(dd):.1f}% 最差 10% {np.percentile(dd,10):.1f}%｜網路泡沫中位 {np.median(W[:,0]):.1f}% 金融海嘯中位 {np.median(W[:,1]):.1f}% 2022 中位 {np.median(W[:,6]):.1f}%")
