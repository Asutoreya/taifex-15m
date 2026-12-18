"""同一套簡化模擬（台指多單、理想化可分割部位、微台每邊 2 點成本、不含 0050／放空）比較：
 bin   現行：z≥+1.5（或選擇權 z≥+1.5 且季線上、期貨 z>−1.5）全進，z≤−1.5 全出
 gin   進場分級：部位＝(z−0.5)÷1，z 每多 0.1 加一成，1.5 時滿；只加不減，z≤−1.5 全出
 gout  出場分級：1.5 全進；z 從 −1.0 起每低 0.1 減一成，−2.0 出光
 gboth 兩個都分級
停損都一樣（進場 −2ATR、最高 −3ATR，碰到全出）；美股濾網照現行（擋住不進、弱就半倉）。"""
from live_backtest import *
from zvar import zc
fr=foreign.load(data.R+'data/foreign.csv'); orr=opt_foreign.load(data.R+'data/opt_foreign.csv')
TXa=[b for b in TX if b['d']<='2026-12-17']; D=[b['d'] for b in TXa]
O=np.array([b['o'] for b in TXa]);H=np.array([b['h'] for b in TXa]);Lw=np.array([b['l'] for b in TXa]);C=np.array([b['c'] for b in TXa]);A=np.array([b['atr'] or np.nan for b in TXa]);MA=np.array([b['ma'] or np.nan for b in TXa])
S0=bisect.bisect_left(D,'2018-08-09'); FL={D[i]:filt(D[i]) for i in range(S0-1,len(D))}
cl=lambda x,a,b:min(1.,max(0.,(x-a)/(b-a)))
def up_bin(z,o,i): return 1. if (z>=1.5 or (o>=1.5 and C[i]>MA[i] and z>-1.5)) else 0.
def up_g(z,o,i): return max(cl(z,.5,1.5),cl(o,.5,1.5) if (C[i]>MA[i] and z>-1.5) else 0.)
def dn_bin(z): return 0. if z<=-1.5 else 1.
def dn_g(z): return cl(z,-2.,-1.)
M={'bin':(up_bin,dn_bin),'gin':(up_g,dn_bin),'gout':(up_bin,dn_g),'gboth':(up_g,dn_g)}
def sim(ZT,ZO,method='bin',start='2018-08-09',end='2026-12-17',cost=2.):
    up,dn=M[method]; s=bisect.bisect_left(D,start); e=bisect.bisect_right(D,end)
    eq=1.;q=0.;f=0.;ft=0.;stop=ext=L=hf=0.;out=[];ex=[];ntr=0
    for i in range(s,e):
        eq+=q*(O[i]-C[i-1])
        if ft!=f:
            if f==0 and ft>0:
                fl=FL[D[i-1]]
                if fl['skip']: ft=0.
                else:
                    hf=fl['size'];L=min(2.5,.15/(2*A[i-1]/O[i]));stop=O[i]-2*A[i-1];ext=O[i]; ntr+=1
            nq=ft*L*hf*eq/O[i] if ft>0 else 0.
            if ft<f or f==0: pass
            eq-=abs(nq-q)*cost*O[i]/O[i]*0+abs(nq-q)*cost/1.; q=nq; f=ft
        if q>0 and Lw[i]<=stop:
            px=min(stop,O[i]); eq+=q*(px-O[i])-q*cost; q=0.;f=0.;ft=0.; out.append((D[i],eq)); ex.append(0.); continue
        eq+=q*(C[i]-O[i]); ex.append(q*C[i]/eq)
        if q>0: ext=max(ext,H[i]); stop=max(stop,ext-3*A[i])
        z=ZT.get(D[i],0.); o=ZO.get(D[i],0.)
        tgt=min(max(f,up(z,o,i)),dn(z)) if f>0 else (up(z,o,i) if dn(z)>0 else 0.)
        ft=np.floor(tgt*10+1e-9)/10
        out.append((D[i],eq))
    return out,np.mean(ex),ntr
def rets(v): x=np.array([1.]+[a[1] for a in v]); return x[1:]/x[:-1]-1
def stats(r):
    v=np.cumprod(1+r); y=len(r)/252; dd=(v/np.maximum.accumulate(v)-1).min()
    return dict(cagr=(v[-1]**(1/y)-1)*100,sh=r.mean()/r.std(ddof=1)*252**.5,dd=dd*100)
def ens(rs): return np.mean(rs,0)
def show(lab,r,ex=None,ref=None):
    s=stats(r); t=f"{lab:34s} 年化 {s['cagr']:6.1f}%  Sharpe {s['sh']:.2f}  回檔 {s['dd']:6.1f}%"
    if ex is not None: t+=f"  平均槓桿 {ex:.2f}"
    if ref: k=ref/ex; s2=stats(r*k); t+=f" ｜調到同槓桿：年化 {s2['cagr']:6.1f}% 回檔 {s2['dd']:6.1f}%"
    print(t); return s
Z={(l,w):(zc(fr,l,w),zc(orr,l,w)) for l in (3,4,5,6,7,8) for w in (40,60,90)}
if __name__=='__main__':
    print('=====')
    base={}
    for m in M:
        v,ex,n=sim(*Z[(5,60)],m); base[m]=(rets(v),ex); 
    ref=base['bin'][1]
    print('5 天、單一版本')
    for m in M: show(m,base[m][0],base[m][1],ref)
    print('\n4～7 天各 1/4 分散')
    E={}
    for m in M:
        rs=[];xs=[]
        for l in (4,5,6,7): v,ex,n=sim(*Z[(l,60)],m); rs.append(rets(v)); xs.append(ex)
        E[m]=(ens(rs),np.mean(xs)); show('分散 '+m,*E[m],ref)
    print('\n每個天數單獨（Sharpe）：')
    for l in (3,4,5,6,7,8):
        print(l,'天',{m:round(stats(rets(sim(*Z[(l,60)],m)[0]))['sh'],2) for m in M})
    print('\n18 組（天數 3～8 × 標準差 40/60/90）：中位數，以及比現行好的比例')
    G={m:[] for m in M}
    for k in Z:
        for m in M: v,ex,n=sim(*Z[k],m); r=rets(v); G[m].append((stats(r),ex))
    for m in M:
        sh=np.array([s['sh'] for s,_ in G[m]]); b=np.array([s['sh'] for s,_ in G['bin']]); dd=np.array([s['dd'] for s,_ in G[m]])
        print(f"  {m:6s} Sharpe 中位 {np.median(sh):.2f}（最差 {sh.min():.2f}）比現行好 {np.mean(sh>b):.0%}；回檔中位 {np.median(dd):.1f}%；年化中位 {np.median([s['cagr'] for s,_ in G[m]]):.1f}%")
    print('\n前後兩段（5 天；分散 4～7）')
    for a,b in (('2018-08-09','2022-09-30'),('2022-10-01','2026-12-17')):
        o={}
        for m in M:
            r1=rets(sim(*Z[(5,60)],m,start=a,end=b)[0]); r4=ens([rets(sim(*Z[(l,60)],m,start=a,end=b)[0]) for l in (4,5,6,7)])
            o[m]=(round(stats(r1)['sh'],2),round(stats(r4)['sh'],2))
        print(' ',a[:7],'～',b[:7],'（單一, 分散）',o)
