"""緊停損 vs 加大倍數小一點：同一套 81 組鄰近參數看回檔的尾巴。"""
exec(open(__file__.replace('cr11','cr10')).read().split("res={}")[0])
import usmkt, live_backtest as LB
fr=foreign.load(R+'data/foreign.csv'); orr=opt_foreign.load(R+'data/opt_foreign.csv')
def setup(kb,tb,mul):
    SG.KB,SG.TB=kb,tb; usmkt.VIX_MULT=mul; LB._f.clear()
def nb():
    out=[]
    for l,w,a,b in itertools.product((4,5,6),(40,60,90),(1.25,1.5,1.75),(-1.25,-1.5,-1.75)):
        sc=lambda z:{d:(v*1.5/a if v>0 else v*1.5/-b) for d,v in z.items()}
        Q,t2,_=rules(end='2026-12-17',ZT=sc(zc(fr,l,w)),ZO=sc(zc(orr,l,w))); out.append(st(account(Q,t2,mult=M)))
    return out
for lab,kb,tb,mul in [('不加大（12/19 前）',2,3,1.0),('現在：×1.5',2,3,1.5),('×1.5＋初始停損 1ATR',1,3,1.5),('×1.5＋移動停損 2ATR',2,2,1.5),('×1.25',2,3,1.25)]:
    setup(kb,tb,mul)
    if mul==1.0: usmkt.VIX_BOOST=999.
    R_,tx,_=rules(end='2026-12-17'); s=st(account(R_,tx,mult=M)); n=nb()
    q=lambda k,p:np.percentile([x[k] for x in n],p)
    print(f"{lab:20s}｜40萬 {s['fin']:6.0f}萬 年化 {s['cagr']:5.1f}% Sh {s['sh']:.2f} 回檔 {s['dd']:5.1f}%｜81 組：年化中位 {q('cagr',50):5.1f}% Sharpe 中位 {q('sh',50):.2f} 回檔中位 {q('dd',50):5.1f}% 最差 5% {q('dd',5):5.1f}%")
    usmkt.VIX_BOOST=25.
