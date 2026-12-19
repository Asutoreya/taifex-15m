from cr1 import *
print('== 基本部位：收盤在 N 日線上才抱 1 倍（像你的 0050 規則），跌破就空手')
print('   加碼：大跌後落底訊號出現 → 就算還在線下也先買 L 倍，回到前高或滿一年、或再破低點 8% 才停')
def trend(C,k):
    cs=np.cumsum(np.r_[0,C]); ma=np.r_[np.full(k-1,np.nan),(cs[k:]-cs[:-k])/k]; return (C>ma).astype(float)
def run(D,en,k=60,L=2.,mk=None,stop=.08):
    out=[]
    for nm,m in MK.items():
        ds,C=series(m)
        if en=='vix': j=bisect.bisect_left(ds,'1990-06-01'); ds,C=ds[j:],C[j:]
        st,ev=signals(ds,C,D=D,entry=en,stop=stop) if en else (np.zeros(len(C)),[])
        b=trend(C,k); s0=252
        r=np.r_[0,C[1:]/C[:-1]-1]
        def go(w):
            e=np.r_[0,0,w[:-2]]; return (e*r-np.maximum(e-1,0)*.02/252-np.abs(np.diff(np.r_[0,e]))*.001)[s0:],e[s0:]
        pb,eb=go(b); po,eo=go(np.where(st>0,L,b))
        k_=eo.mean()/max(eb.mean(),1e-9); ps,_=go(b*k_)
        out.append((nm,met(po),met(pb),met(ps),len(ev),eo.mean(),eb.mean()))
    return out
for k in (60,200):
    print(f'\n-- 基本＝{k} 日線')
    o=run(0,None,k); print('  只有基本部位：',' '.join(f"{x[0]} {x[2]['cagr']:.1f}%/{x[2]['dd']:.0f}%" for x in o))
    for D in (.2,.25,.3):
        for en in ('now','bounce10','ma20','vix'):
            for L in (1.,2.):
                o=run(D,en,k,L)
                print(f"  跌{D*100:.0f}% {en:9s} 加到 {L:.0f} 倍｜年化比基本 {np.mean([x[1]['cagr']-x[2]['cagr'] for x in o]):+5.1f} 點（{sum(x[1]['cagr']>x[2]['cagr'] for x in o)}/6）回檔 {np.mean([x[1]['dd']-x[2]['dd'] for x in o]):+5.1f} 點｜比同平均部位的基本 Sharpe {np.mean([x[1]['sh']-x[3]['sh'] for x in o]):+.2f}（{sum(x[1]['sh']>x[3]['sh'] for x in o)}/6）")
print('\n60 日線＋跌 25% 反彈 10% 加到 2 倍，各市場（策略｜只有基本｜同平均部位）')
for nm,a,b,c,n,eo,eb in run(.25,'bounce10',60,2.):
    print(f"  {nm:6s} {n:2d} 次 {a['cagr']:5.1f}% {a['dd']:5.1f}% Sh{a['sh']:.2f}｜{b['cagr']:5.1f}% {b['dd']:5.1f}% {b['sh']:.2f}｜{c['cagr']:5.1f}% {c['dd']:5.1f}% {c['sh']:.2f}")
