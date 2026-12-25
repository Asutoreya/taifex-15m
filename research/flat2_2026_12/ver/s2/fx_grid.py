"""外國指數的結果穩不穩：不扣成本、等 60／75／90 分、跳空門檻 0.1～0.3；台指用『比自己過去 250 天中位數高』會怎樣；規格的夜盤數字（含週五）對帳。"""
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/ver/s2'); sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/ver/s1')
from fx_vol import *
def table(D):
    I=np.array([x[0] for x in D]); r=np.array([x[2] for x in D]); v=np.array([x[3] for x in D]); m=np.array([x[4] for x in D]); wk=np.array([dt.date.fromisoformat(x[1]).toordinal()//7 for x in D])
    def df(h,idx):
        n=dn=0.; i,a,g=I[idx],r[idx],h[idx]
        for q in range(8):
            x,y=a[(i==q)&g],a[(i==q)&~g]
            if len(x)>5 and len(y)>5: w=1/(1/len(x)+1/len(y)); n+=w*(x.mean()-y.mean()); dn+=w
        return n/dn
    uw=np.unique(wk); by={w:np.flatnonzero(wk==w) for w in uw}; rng=np.random.default_rng(3); al=np.arange(len(r)); B_=[np.concatenate([by[w] for w in rng.choice(uw,len(uw))]) for _ in range(120)]; out=[]
    for h in(v>=.015,m>=1): e=df(h,al); s=np.std([df(h,b) for b in B_]); out.append(f'{e:+.3f}（t {e/s:.1f}）')
    pos=sum((r[(I==q)&(m>=1)].mean()>r[(I==q)&(m<1)].mean()) for q in range(8)); return len(r),round(r.mean(),3),*out,f'{pos}/8 個指數為正'
for wait,gk,cost in((75,.2,.0002),(75,.2,0.),(60,.2,0.),(90,.2,0.),(75,.1,0.),(75,.3,0.),(30,.2,0.),(120,.2,0.)):
    D=[]
    for q,k in enumerate(IX): D+=[(q,)+t for t in trades(k,wait,gk,cost)]
    print(f'等 {wait} 分、跳空>{gk} ATR、成本 {cost*100:.2f}%：筆數、平均、高－低（1.5%）、高－低（自己中位）',*table(D),flush=True)
# 台指：相對自己過去 250 天中位數
from vol import B,G,N
import shorts as Q
vd=Q.atr/Q.dc; ok=np.flatnonzero(np.isfinite(vd)); med={}
for j,i in enumerate(ok): med[Q.dates[i]]=np.median(vd[ok[max(0,j-250):j+1]]) if j>=60 else np.nan
for nm,L in(('gap10 全部日子',[t for t in B if t['kind']=='g']),('gap10 允許',G),('night 全部',[t for t in B if t['kind']=='n']),('night 允許',N)):
    r=np.array([t['r'] for t in L]); x=np.array([t['v']/med[t['vd']] for t in L]); k=np.isfinite(x); r,x=r[k],x[k]; h=x>=1; d=r[h].mean()-r[~h].mean(); print(f'台指 {nm}：比自己中位高 {h.sum()} 筆 {r[h].mean():+.3f}、低 {(~h).sum()} 筆 {r[~h].mean():+.3f}，差 {d:+.3f}（t {d/(r[h].var()/h.sum()+r[~h].var()/(~h).sum())**.5:.1f}）')
