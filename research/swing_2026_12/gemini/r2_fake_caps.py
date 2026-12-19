"""假訊號 1998～2026：多單總槓桿上限 3 倍、放空總槓桿上限 2.5 倍。"""
import sys, inspect; sys.path.insert(0,'/home/claude/work/st')
exec(open('t4.py').read().split("VAR=[")[0].replace("print('=====')",""))
print('=====')
SRC=inspect.getsource(LB.account)
SRC=SRC.replace("    def buy(Lt,px):\n","    def buy(Lt,px):\n        Lt=min(Lt,LCAP)\n",1)
p1="if kind=='post': sq=np.floor(eq*swing.lev_cap(o,at)*post_k/(o*mult)+1e-9)"; assert p1 in SRC
SRC=SRC.replace(p1,"if kind=='post': sq=np.floor(eq*min(swing.lev_cap(o,at)*post_k,PCAP)/(o*mult)+1e-9)",1)
exec(SRC,LB.__dict__)
for lab,lc,pk,pc in (('多單上限 3 倍、放空 ×1.25',3.,1.25,9.),('多單上限 3 倍、放空 ×1.25 但總槓桿 ≤2.5',3.,1.25,2.5),('多單 3.75、放空 ×1.25 但總槓桿 ≤2.5',9.,1.25,2.5)):
    LB.LCAP=lc; LB.PCAP=pc; res=[]
    for s in range(60):
        SG.LIVE_START=START; R_=SG.run_rules(TXS,LB.SX,fake(s),{},{},wrap(mkf(True,True),'fake','half'))
        v=LB.account(R_,TXS,cap=4e6,mult=10.,start=START,post_k=pk); e=np.array([x[1] for x in v])
        res.append(((e/np.maximum.accumulate(e)-1).min()*100,[wdd(v,a,b) for _,a,b in WIN]))
    dd=np.array([x[0] for x in res]); W=np.array([x[1] for x in res])
    print(f'{lab}：全期回檔中位 {np.median(dd):.1f}% 最差 10% {np.percentile(dd,10):.1f}%｜網路泡沫 {np.median(W[:,0]):.1f}% 金融海嘯 {np.median(W[:,1]):.1f}%（最差 10% {np.percentile(W[:,1],10):.1f}%）2022 {np.median(W[:,6]):.1f}%',flush=True)
