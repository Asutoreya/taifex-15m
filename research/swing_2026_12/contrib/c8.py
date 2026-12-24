"""分段倍數總比較：U＝上限也跟著放大（×1.25 時多單最多 3.75 倍）、K＝總槓桿上限不變（多單 3 倍）。起始 50、100、200 萬，每月 +2 萬，5 年和 10 年。
另外算：第一次超過 100 萬以前，最多賠掉幾個月的投入。"""
import c2, pickle
from c2 import *
PU={'照規則':[(None,1.)],'<100萬 ×1.25':[(100,1.25),(None,1.)],'<100萬 ×1.5':[(100,1.5),(None,1.)],'<100萬 ×2':[(100,2.),(None,1.)],'<200萬 ×1.25':[(200,1.25),(None,1.)],'<200萬 ×1.5':[(200,1.5),(None,1.)],'<100 ×1.5、<300 ×1.25':[(100,1.5),(300,1.25),(None,1.)],
    '一直 ×1.25':[(None,1.25)],'一直 ×1.5':[(None,1.5)],'>300萬 ×0.8':[(300,1.),(None,.8)],'>500萬 ×0.8':[(500,1.),(None,.8)],'>1000萬 ×0.8':[(1000,1.),(None,.8)],'<100 ×1.25、>500 ×0.8':[(100,1.25),(500,1.),(None,.8)]}
def use(f):
    c2.X=pickle.load(open(CA+f,'rb')); c2.KS=sorted(c2.X); c2.B=c2.X[1.]; return c2.KS
def tier2(st,KS): lim=[a for a,_ in st[:-1]]; ks=np.array([KS.index(k) for _,k in st]); return lambda W: ks[np.searchsorted(lim,W,side='right')]
def small(D,W0,k,KS,lim=100,add=ADD):
    """門檻以下那段：到第一次超過 lim 為止，餘額（扣掉投入）從最高點最多少掉幾萬元；花幾個月到 lim。"""
    A=D[k]; N,H=A.shape; M=H//DM; W=np.full(N,float(W0)); pk=np.zeros(N); pl=np.zeros(N); worst=np.zeros(N); mon=np.full(N,M+1); on=np.ones(N,bool)
    for m in range(M):
        if m: W=W+add
        g=np.maximum(A[:,m*DM:(m+1)*DM].astype(float),-.98); c=np.cumprod(1+g,1); q=pl[:,None]+W[:,None]*(c-1); p2=np.maximum.accumulate(np.maximum(q,pk[:,None]),1); w=(q-p2).min(1); worst=np.where(on,np.minimum(worst,w),worst); pk=p2[:,-1]; pl=q[:,-1]; W=W*c[:,-1]
        hit=on&(W>=lim); mon[hit]=m+1; on&=~hit
    return worst,mon
if __name__=='__main__':
    for f,nm in (('_x.pkl','U：上限也放大'),('_x3.pkl','K：總槓桿上限不變（多單 3 倍、放空 3.125 倍）')):
        KS=use(f); print('\n########',nm)
        for w,wn in (('A','照回測'),('B','打折'),('C','打折＋環境普通'),('D','訊號沒用＋環境普通')):
            D=c2.world(w,4000,1260,ks=KS)
            for W0 in (50,100,200):
                print('== %s %s 起始 %d 萬'%(w,wn,W0)); b=None
                for p,st in PU.items():
                    if W0>=100 and '<100萬' in p or W0>=200 and '<200萬' in p: continue
                    W,dd,bd,put=simulate(D,W0,tier2(st,KS)); g=[ce(W,x) for x in (1,2,3,5)]; b=b or g
                    print('  %-20s 一成%5.0f 中位%6.0f 九成%7.0f ｜少於投入%5.1f%% ｜操作回檔≤−35%% %3.0f%% ≤−50%% %3.0f%% ｜餘額掉35%% %3.0f%% ｜效用 γ1%+6.1f γ2%+6.1f γ3%+6.1f γ5%+6.1f'%(p,*np.percentile(W,[10,50,90]),100*(W<put).mean(),100*(dd<=-.35).mean(),100*(dd<=-.5).mean(),100*(bd<=-.35).mean(),*[100*(x/y-1) for x,y in zip(g,b)]))
            print('  50 萬起、還沒到 100 萬以前：',' ｜ '.join('×%.2f 最多賠 中位%.0f 萬、最差一成%.0f 萬（＝%.0f 個月投入）、到 100 萬要 %.0f 個月（中位）'%(k,np.median(a),np.percentile(a,10),-np.percentile(a,10)/2,np.median(m)) for k in (1.,1.25,1.5,2.) for a,m in [small(D,50,k,KS)]))
