"""(1) 開盤基準改用 08:45～09:15 任一時間，09:00 有沒有特別？(2) A0 再加「也要在 09:00 價／加權開盤同一側」有沒有比較好？(3) 誘多急殺的日子長怎樣：10:00 時已經跌多少、之後還跌多少。"""
from base9 import *
P10=px(600); u=ap*IP; a0=gapc(P845,REF,P10,.2); f=lambda sd,m=None:(lambda r:one(r[0],r[2]))(go(sd,mask=m))
print('(1) 跳空＝X 點期貨價 − 05:00 收盤 >0.2 ATR，10:00 還在 X 點價同一側'); 
for k in (526,530,535,540,541,545,550,555,560):
    q=P845 if k==526 else px(k,'o'); s=gapc(q,REF,P10,.2); n=np.where(a0==0,s,0); print(' %s 全部 %s｜空手 %s‖不在現規則裡的 %s｜空手 %s'%('08:45' if k==526 else hhmm(k-1),f(s),f(s,NOPOS),f(n),f(n,NOPOS)))
print('(2) 現規則 A0（θ.2）加條件，留下的／刪掉的；p＝隨機刪同樣筆數，留下的平均有沒有這麼好')
rng=np.random.default_rng(3)
def filt(nm,keep,valid=None):
    for lab,m in (('全部',ok),('空手',ok&NOPOS)):
        m=m if valid is None else m&valid; d,s,x,R=go(a0,mask=m); k=keep[d]; 
        if k.sum()<20 or (~k).sum()<8: print(' ',nm,lab,'筆數太少'); continue
        r=np.array([rng.permutation(x)[:k.sum()].mean() for _ in range(4000)]); print('  %-26s'%nm,lab,'原本',one(d,x),'｜留',one(d[k],x[k]),'｜刪',one(d[~k],x[~k]),'p %.3f'%np.mean(r>=x[k].mean()),'總和 %.1f→%.1f ATR'%(x.sum(),x[k].sum()))
sg=np.sign
filt('10:00 在期貨 09:00 價同側',sg(P10-P900)==a0)
I10=IC('10:00'); v=np.isfinite(IO)&np.isfinite(I10)&np.isfinite(I1)&np.isfinite(IP)
filt('10:00 加權在第一筆同側',sg(I10-IO)==a0,v); filt('10:00 加權在 09:01 同側',sg(I10-I1)==a0,v); filt('10:00 加權在 09:05 同側',sg(I10-I5)==a0,v); filt('10:00 加權在昨收同側',sg(I10-IP)==a0,v)
filt('09:00 期貨比 08:45 更遠',sg(P900-P845)==a0)
print('(3) 平開（≤0.2 ATR）→ 先拉高 >φ → 10:00 跌破 08:45 開盤 θ 的日子（只看做空那邊；ATR 單位、沒有停損停利、沒扣成本）')
b=at(ALL,1,600); HI=np.array([H[D0[q]:b[q]+1].max() if ok[q] else np.nan for q in ALL]); LO=np.array([L[D0[q]:b[q]+1].min() if ok[q] else np.nan for q in ALL]); CE=np.where(END>=0,C[np.maximum(END,0)],np.nan)
g=(P845-REF)/A; fl=ok&(abs(g)<=.2)
def tab(nm,m):
    d=np.flatnonzero(m); a=(HI-P10)[d]/A[d]; r=(CE-P10)[d]/A[d]; lo=np.array([L[b[q]+1:END[q]+1].min() for q in d]); w=(P10[d]-lo)/A[d]
    print('  %-26s %4d 天｜最高點到 10:00 已跌 %.2f｜10:00 到收盤 平均 %+.3f 中位 %+.3f 收更低 %.0f%%｜10:00 後還再跌 >0.5 ATR 的 %.0f%%（到過最低）收盤還在 −0.5 以下 %.0f%%'%(nm,len(d),np.median(a),r.mean(),np.median(r),100*(r<0).mean(),100*(w>.5).mean(),100*(r<-.5).mean()))
tab('全部日子',ok); tab('平開的日子',fl)
for ph,t in ((.1,0),(.1,.1),(.2,0),(.2,.1),(.2,.2)): tab(f'誘多 φ{ph} 跌破 θ{t}',fl&((HI-P845)/A>ph)&((P10-P845)/A<-t))
tab('平開＋10:00 低於 09:00 .1',fl&((P10-P900)/A<-.1)); tab('平開＋10:00 低於 09:00 .3',fl&((P10-P900)/A<-.3))
big=ok&((CE-P845)/A<-.75); d=np.flatnonzero(big); ch=(P10-P845)[d]/A[d]; print('  日盤大跌（收盤比 08:45 低 >0.75 ATR）%d 天：平開的佔 %.0f%%；到 10:00 已經跌掉整天的 %.0f%%（中位）；現規則那天有做空 %.0f%%、做多 %.0f%%'%(len(d),100*np.mean(abs(g[d])<=.2),100*np.median(ch/((CE-P845)[d]/A[d])),100*np.mean(a0[d]<0),100*np.mean(a0[d]>0)))
print('(4) 高波動（ATR>2%）和近兩年，新的進場（現規則沒訊號）')
hv=ap>.02; rec=np.array(DATES)>='2025-01-01'; new=ok&(a0==0)
for nm,s in (('F2 θ.2',gapc(P900,REF,P10,.2)),('F4 θ.2',mom(P10,P900,.2)),('F4 θ.4',mom(P10,P900,.4)),('X1 θ.2',gapc(IO,IP,I10,.2,u)),('X2 θ.2',mom(I10,IO,.2,u)),('T1 φ.1 θ.1',np.where(fl&((HI-P845)/A>.1)&((P10-P845)/A<-.1),-1,0)+np.where(fl&((P845-LO)/A>.1)&((P10-P845)/A>.1),1,0))): print('  %-12s ATR>2%% %s｜空手 %s｜2025 起 %s｜空手 %s'%(nm,f(s,new&hv),f(s,new&hv&NOPOS),f(s,new&rec),f(s,new&rec&NOPOS)))
