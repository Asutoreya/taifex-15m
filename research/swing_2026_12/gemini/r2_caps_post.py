import sys, itertools, os, inspect, numpy as np; sys.path.insert(0,'/home/claude/work/st')
exec(open('s6.py').read().split("Q,t2,_=rules(end=END)")[0].replace("print('=====')",""))
print('=====')
SRC2=SRC.replace("    def buy(Lt,px):\n","    def buy(Lt,px):\n"+"        Lt=min(Lt,LCAP)\n",1)
p1="if kind=='post': sq=np.floor(eq*swing.lev_cap(o,at)*post_k/(o*mult)+1e-9)"; assert p1 in SRC2
exec(SRC2.replace(p1,"if kind=='post': sq=np.floor(eq*min(swing.lev_cap(o,at)*post_k,PCAP)/(o*mult)+1e-9)",1),LB.__dict__)
Q,t2,_=rules(end=END); T={b['d']:b for b in t2}
for cap in (9.,3.0):
    for pk,pc in ((1.0,9.),(1.25,9.),(1.25,2.5)):
        LB.LCAP=cap; LB.PCAP=pc; v=LB.account(Q,t2,mult=M,post_k=pk); s=summ(v); s0=st(v)
        o=[summ(LB.account(q,t,mult=M,post_k=pk)) for q,t in NB]; P=lambda k,p:np.percentile([x[k] for x in o],p)
        o8=summ(LB.account(Q,t2,mult=M,post_k=pk,cap=8e4))
        print(f"多單上限 {'3.75' if cap>5 else cap}｜放空 ×{pk}{'（總槓桿上限 2.5）' if pc<5 else ''}：主參數 年化 {s['cagr']:.1f}% 回檔 {s['dd']:.1f}% Sh(頁面算法) {s0['sh']:.2f} Sh(對數) {s['sh']:.2f}｜8 萬 年化 {o8['cagr']:.1f}%｜81 組 年化中位 {P('cagr',50):.1f}% Sh 中位 {P('sh',50):.2f} 最差 5% Sh {P('sh',5):.2f} 回檔中位 {P('dd',50):.1f}% 最差 5% {P('dd',5):.1f}%")
LB.LCAP=9.; LB.PCAP=9.
