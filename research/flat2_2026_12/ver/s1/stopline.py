"""停用線（從高點掉 5 ATR）看 r（0.75 停損）而小帳戶實際做 rS（0.5 停損）：重抽 2 萬條，5 年。"""
import pickle,numpy as np
S='/tmp/claude-0/s/639170154110/scratchpad/'; G,T=pickle.load(open(S+'ver/tmp/shorts.pkl','rb'))
g=[t for t in G if t['busy']==0 and t['d']>='2015-06-15']; n=[t for t in T if t['d']>='2015-06-15' and t['st1']=='flat' and t['b1']==0]
rng=np.random.default_rng(1)
def dd(x): c=np.cumsum(x,1); return c-np.maximum.accumulate(np.c_[np.zeros(len(c)),c],1)[:,1:]
def first(D,line): h=D<=line; k=h.argmax(1); k[~h.any(1)]=10**6; return k
for nm,q,per in (('gap10',g,23),('night',n,11)):
    R=np.array([[t['r'],t['rS']] for t in q]); print(f'\n== {nm}：{len(q)} 筆，r 和 rS 相關 {np.corrcoef(R.T)[0,1]:.2f}，結果不同的筆數 {(abs(R[:,0]-R[:,1])>.01).sum()}（{(abs(R[:,0]-R[:,1])>.01).mean()*100:.0f}%）')
    for lab,sh in (('優勢還在',0.),('優勢消失（平均 0）',1.),('變成反向（平均 −0.05）',None)):
        X=R-R.mean(0)*(1 if sh==1. else 0) if sh is not None else R-R.mean(0)-.05
        idx=rng.integers(0,len(X),(20000,per*5)); a=dd(X[idx,0]); b=dd(X[idx,1]); ka=first(a,-5); kb=first(b,-5)
        both=(ka<10**6)&(kb<10**6); gapdd=b[np.arange(len(b))[ka<10**6],ka[ka<10**6]] if (ka<10**6).any() else np.array([np.nan])
        lateS=(kb<ka)   # 實際做的先到 −5，但線上看的還沒到
        deep=np.where(ka<10**6,b.min(1),b.min(1))
        # 線上邏輯：rS 帳戶在 r 觸線時停（之後不做）→ 停之前 rS 最深
        m=np.array([b[i,:min(ka[i]+1,b.shape[1])].min() for i in range(len(b))]); m2=np.array([b[i,:min(kb[i]+1,b.shape[1])].min() for i in range(len(b))])
        print(f'{lab:14s} 5 年內停用：看 r {(ka<10**6).mean()*100:5.1f}%｜看 rS {(kb<10**6).mean()*100:5.1f}%｜rS 先到線而沒停 {lateS.mean()*100:5.1f}%｜停用前 rS 最深：看 r 中位 {np.median(m):.1f}、最差 5% {np.percentile(m,5):.1f}；看 rS 中位 {np.median(m2):.1f}、最差 5% {np.percentile(m2,5):.1f}')
# 換成錢：40 萬、2026/12/24 的 ATR 1416.2；以及「剛好 2%」的上限
A=1416.2; cap=4e5
print('\n錢：40 萬、1 口微台：1 ATR＝',round(A*10),'元＝資金',round(A*10/cap*100,2),'% → −5 ATR＝',round(-5*A*10/cap*100,1),'%；0.75 版剛好 2% 風險時 −5 ATR＝',round(-5*.02/.75*100,1),'%；0.5 版剛好 2% 風險時＝',round(-5*.02/.5*100,1),'%')
