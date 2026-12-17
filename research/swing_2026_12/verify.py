from etf2 import *
from boot import PKG
print('--- 兩套不同寫法互相核對（建議版）')
a=run(**PKG['建議']); b,_=sim2('m',mode=1,SW=vs(.01)); line('引擎 A',a); line('引擎 B（另外寫的）',b); print('最大差',np.max(np.abs(a/b-1)).round(3))
print('--- 偷看未來檢查：把某天之後的價格與訊號全改成亂數，之前的資金曲線不能變')
import eng
rng=np.random.default_rng(1)
for cut in('2021-03-03','2024-07-15','2026-04-01'):
    c=ix[cut]; s=[x.copy() for x in(O,H,L,C,A,RS,eo,ec,vs(.01),SM0,has,ENT,EXT,K,SE,SX)]
    for k in range(8): s[k][c:]=s[k][c:]*rng.uniform(.5,1.5)
    s[8][c:]=rng.random(n-c); s[11][c+1:]=rng.random(n-c-1)<.3; s[12][c+1:]=rng.random(n-c-1)<.3
    p=dict(P0); kw=dict(PKG['建議']); kw.pop('SW'); p.update(kw); v,_,_,_=eng.sim(*s,S0,S1,np.array([float(p[k]) for k in KEYS]),np.zeros((900,5)))
    m=c-S0; print(cut,'之前最大差',np.max(np.abs(v[:m-1]/a[:m-1]-1)))
print('--- z 81 鄰居的標準差'); 
from zvar import zc,frows,orows
import itertools
S=[st(run(*sig(zin=x,zo_in=x,zout=y,ZT=zc(frows,l,w),ZO=zc(orows,l,w))))['sh'] for l,w,x,y in itertools.product((4,5,6),(40,60,90),(1.25,1.5,1.75),(-1.25,-1.5,-1.75))]; print(np.std(S).round(3))
print('--- 兩個跌停／漲停的壓力（槓桿 2.5／3／1.5）'); 
for l in(1.5,2,2.5,3): print(l,'倍：1 根跌停',-l*10,'%  連 2 根',round(((1-.1*l)*(1-.1*l/(1-.1*l)*.9)-1)*100,1) if l<10 else '')
print('--- 最大回檔期間（建議）'); w=np.concatenate([[1.],a]); pk=np.maximum.accumulate(w); d=w/pk-1; i=d.argmin(); print(d.min(),(['s']+D[S0:S1])[i]); 
mm={D[S0+i]:(run()[i],a[i]) for i in range(0)}

