from sl import *
from zvar import zc,frows,orows
import itertools
PKG=dict(現行=dict(), 補槓桿=dict(mode=1,band=.1,addR=0,lock=0), 補槓桿鎖本=dict(mode=1,band=.1,addR=0,lock=1), 波動0050=dict(SW=vs(.01)), 建議=dict(mode=1,band=.1,addR=0,lock=0,SW=vs(.01)), 建議鎖本=dict(mode=1,band=.1,addR=0,lock=1,SW=vs(.01)),
 保守=dict(mode=1,band=.1,addR=0,lock=0,SW=vs(.01),lmax=2.,risk=.1), 積極=dict(mode=1,band=.1,addR=0,lock=0,SW=vs(.01),lmax=3.,risk=.15), 現行加槓桿=dict(lmax=3.,risk=.15), 現行2倍=dict(lmax=2.,risk=.10), 現行含散戶空=dict(rs=1), 建議含散戶空=dict(mode=1,band=.1,addR=0,lock=0,SW=vs(.01),rs=1))
if __name__=='__main__':
    X={k:ret(run(**v)) for k,v in PKG.items()}; T_=len(X['現行']); rng=np.random.default_rng(7)
    @nb.njit(cache=True)
    def ddm(X,ix):
        B=ix.shape[0]; K_=X.shape[0]; out=np.empty((B,K_,3))
        for b in range(B):
            for k in range(K_):
                w=1.;p=1.;d=0.;s=0.;s2=0.
                for t in ix[b]:
                    r=X[k,t]; w*=1+r; p=max(p,w); d=min(d,w/p-1); s+=r; s2+=r*r
                T=ix.shape[1]; m=s/T; out[b,k,0]=d*100; out[b,k,1]=(w**(252/T)-1)*100; out[b,k,2]=m/np.sqrt(s2/T-m*m)*252**.5
        return out
    M=np.array(list(X.values())); B=5000
    for bl in(20,60):
        st0=rng.integers(0,T_,(B,T_//bl+1)); ix=((st0[:,:,None]+np.arange(bl))%T_).reshape(B,-1)[:,:T_]
        o=ddm(M,ix); ks=list(X); print(f'區塊 {bl} 天重抽 {B} 次')
        for i,k in enumerate(ks):
            s=st(run(**PKG[k])); d=o[:,i,:]-o[:,0,:]
            print(f"{k:8s} 歷史 {s['fin']:6.0f}萬 {s['cagr']:5.1f}% Sh{s['sh']:.2f} DD{s['dd']:.1f} Ulcer{s['ulcer']:.1f}｜重抽回檔 中位{np.median(o[:,i,0]):.1f} 最差5% {np.percentile(o[:,i,0],5):.1f} P(>30%){np.mean(o[:,i,0]<-30)*100:.1f}% P(>40%){np.mean(o[:,i,0]<-40)*100:.1f}%｜比現行：年化 {np.median(d[:,1]):+.1f}（{np.percentile(d[:,1],5):+.1f}～{np.percentile(d[:,1],95):+.1f}）贏{np.mean(d[:,1]>0)*100:.0f}%，Sharpe {np.median(d[:,2]):+.2f} 贏{np.mean(d[:,2]>0)*100:.0f}%，回檔較小{np.mean(d[:,0]>0)*100:.0f}%")
    print('\n81 個鄰居訊號'); al=[]
    for l,w,a,b in itertools.product((4,5,6),(40,60,90),(1.25,1.5,1.75),(-1.25,-1.5,-1.75)):
        e=sig(zin=a,zo_in=a,zout=b,ZT=zc(frows,l,w),ZO=zc(orows,l,w)); al.append([ [st(run(*e,**PKG[k]))[q] for q in('cagr','sh','dd','ulcer')] for k in PKG])
    al=np.array(al)
    for i,k in enumerate(PKG):
        d=al[:,i]-al[:,0]; print(f"{k:8s} 年化中位 {np.median(al[:,i,0]):.1f}% Sharpe {np.median(al[:,i,1]):.2f} 回檔中位 {np.median(al[:,i,2]):.1f} 最差 {al[:,i,2].min():.1f}｜比現行 年化差中位{np.median(d[:,0]):+.2f} 變好{np.mean(d[:,0]>0)*100:.0f}%｜Sharpe{np.median(d[:,1]):+.3f} 變好{np.mean(d[:,1]>0)*100:.0f}%｜回檔 {np.median(d[:,2]):+.1f} 變小{np.mean(d[:,2]>0.01)*100:.0f}% 變大{np.mean(d[:,2]<-.01)*100:.0f}%")
    print('\n壓力：成本、換月、級距')
    for lab,kw in(('基準成本',{}),('成本×3（每邊6點）',dict(cost=6.)),('每邊0.03%',dict(cost=0.,costp=.0003)),('真實換月＋每邊0.03%',dict(roll=1,cost=0.,costp=.0003)),('今天級距40萬',dict(mult=10*36915/10700)),('0050 成本×2',dict(etfc=.002))):
        print(lab,' ｜ '.join(f"{k} {st(run(**{**PKG[k],**kw}))['fin']:.0f}萬/{st(run(**{**PKG[k],**kw}))['sh']:.2f}/{st(run(**{**PKG[k],**kw}))['dd']:.1f}" for k in('現行','補槓桿','波動0050','建議')))
    print('\n去掉最賺的幾段');
    v,q,tr,_=run(full=True); g=[]
    for t in tr: a,b=int(t[0])-S0,int(t[1])-S0; g.append((np.log1p(X['現行'][a:b+1]).sum(),a,b))
    g=sorted(g)[::-1]
    for m in(0,1,3,5,10):
        keep=np.ones(T_,bool)
        for _,a,b in g[:m]: keep[a:b+1]=False
        print('去掉最賺',m,'筆：',{k:(round(float((np.prod(1+X[k][keep])**(252/T_)-1)*100),1)) for k in('現行','補槓桿','波動0050','建議')})
