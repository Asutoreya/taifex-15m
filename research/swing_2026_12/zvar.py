from eng import *
frows=foreign.load(data.R+'data/foreign.csv'); orows=opt_foreign.load(data.R+'data/opt_foreign.csv')
def zc(rows,look=5,win=60):
    ds=sorted(rows); nv=np.array([rows[d]['net'] for d in ds]); Z={}
    ch=np.full(len(ds),np.nan); ch[look:]=nv[look:]-nv[:-look]
    for i in range(look+40,len(ds)):
        w=ch[max(look,i-win):i]; w=w[~np.isnan(w)]
        sd=w.std()
        if sd: Z[ds[i]]=round(ch[i]/sd,2)
    return Z
if __name__=='__main__':
    print('檢查',max(abs(zc(frows)[d]-ZT[d]) for d in ZT))
    print('--- 單改一個參數')
    for x in(1,1.25,1.5,1.75,2): line(f'進場z {x}',run(*sig(zin=x,zo_in=x)))
    for x in(-1,-1.25,-1.4,-1.5,-1.6,-1.75,-2): line(f'出場z {x}',run(*sig(zout=x)))
    for l in(3,4,5,6,7,10): line(f'變化天數 {l}',run(*sig(ZT=zc(frows,l),ZO=zc(orows,l))))
    for w in(40,50,60,80,100,120): line(f'標準差天數 {w}',run(*sig(ZT=zc(frows,5,w),ZO=zc(orows,5,w))))
    print('--- 組合（各子系統等分資金，每天再平衡）')
    def ens(L): r=np.mean([ret(x) for x in L],0); return np.cumprod(1+r)
    line('出場 −1.25/−1.5/−1.75 各1/3',ens([run(*sig(zout=x),frac=1) for x in(-1.25,-1.5,-1.75)]))
    line('變化天數 4/5/6',ens([run(*sig(ZT=zc(frows,l),ZO=zc(orows,l)),frac=1) for l in(4,5,6)]))
    al=[];import itertools
    for l,w,a,b in itertools.product((4,5,6),(40,60,90),(1.25,1.5,1.75),(-1.25,-1.5,-1.75)):
        al.append(run(*sig(zin=a,zo_in=a,zout=b,ZT=zc(frows,l,w),ZO=zc(orows,l,w)),frac=1))
    sh=[st(v)['sh'] for v in al]; dd=[st(v)['dd'] for v in al]; cg=[st(v)['cagr'] for v in al]
    print('81 個鄰居：Sharpe 中位',np.median(sh).round(2),'範圍',np.percentile(sh,[5,25,75,95]).round(2),'年化中位',np.median(cg).round(1),np.percentile(cg,[5,95]).round(1),'回檔中位',np.median(dd).round(1),np.min(dd).round(1))
    line('81 個平均',ens(al))
