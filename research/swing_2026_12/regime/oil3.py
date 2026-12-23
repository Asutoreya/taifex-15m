"""油價濾網裡 2018 後最好看的幾種：靠幾次事件？拿掉 2026 還在嗎？反向的時候（油漲股跌）過去出現過幾次？"""
from oil2 import *
if __name__=='__main__':
    d,P=pack([N]); f=feats(OIL,d,None); dn,PN=pack(NBN); fL=feats(OIL,F[0]['d'],None); dL,PL=pack(F[::4]); y26=np.array([x>='2026' for x in d])
    R=[]
    for k,m in f.items():
        for md in('skip','half','avoid'): a=score(PN,m,md); R.append((a[:,0].mean(),k,md,a))
    R.sort(key=lambda t:-t[0])
    for v,k,md,a in R[:8]:
        m=f[k]; z=m.copy(); z[y26]=False; b=score(PN,z,md); n=score(P,m,md)[0]; r,s,L=P[0]; on=(np.r_[False,m[:-1]] if md=='avoid' else m[np.maximum(s,0)]&(s>=0))&L; ds=[d[i] for i in np.nonzero(on)[0]]; ep=[ds[0]] if ds else []
        for q,w in zip(ds,ds[1:]):
            if d.index(w)-d.index(q)>10: ep.append(w)
        l=score(PL,fL[k],md)
        print(f"{k:22s} {md:5s} 81組夏普差 {v:+.3f}（{np.mean(a[:,0]>0)*100:.0f}%）、拿掉 2026 {b[:,0].mean():+.3f}（{np.mean(b[:,0]>0)*100:.0f}%）、長期 {l[:,0].mean():+.3f}；主參數 {n[2]:.1f}%／{n[3]:.1f}%；碰到 {len(ds)} 天、{len(ep)} 段：{ep}")
    # 持有多單時每天報酬 vs 前一晚油價，分年
    r,s,L=P[0]; o1=al(lambda q:q/q.shift(1)-1,d).values; nx=np.r_[o1[1:],np.nan]      # 台股 i 日開盤前已知的油價（嚴格早於 i 日＝前一晚）
    for nm,mm in(('2018～2025',~y26),('2026',y26)):
        g=L&mm&np.isfinite(o1); print(nm,'抱多單的日子：油價前一晚漲 ≥3%',round(r[g&(o1>=.03)].mean()*100,2),'%',int((g&(o1>=.03)).sum()),'天；跌 ≥3%',round(r[g&(o1<=-.03)].mean()*100,2),'%',int((g&(o1<=-.03)).sum()),'天；其他',round(r[g&(abs(o1)<.03)].mean()*100,2),'%')
    sp=pd.Series({q:v_[3] for q,v_ in SPX.items()}).sort_index(); j=np.log(pd.DataFrame({'o':OIL,'s':sp}).dropna()).diff(); c=j.o.rolling(60).corr(j.s).dropna(); print('油–標普 60 天相關 <−0.2 的時期（≥20 天）'); st_=None
    for q,v in list(c.items())+[('9999',0)]:
        if v<-.2 and st_ is None: st_=q; lo=v; n=0
        if st_ is not None:
            n+=1; lo=min(lo,v)
            if v>=-.2:
                if n>=20: print('  ',st_,'→',pv,n,'天 最低 %.2f'%lo)
                st_=None
        pv=q
    print('現在',c.index[-1],round(c.iloc[-1],2))
