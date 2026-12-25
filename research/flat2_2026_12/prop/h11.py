"""H11 歐洲相反 → 拆開看：後段走勢＝『跟著標普』（β×SPX 同時段，β 用過去 120 天）＋『自己多走的』。
先寫：『量薄時自己多走的會被本地人修正』如果是普遍的，七個市場『自己多走』的係數都該是負的（歐洲只是跟標普的部分在隔天早上繼續走，蓋過去）。"""
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/prop')
from h10 import *
import statsmodels.api as sm
from h8 import rollb
SP=F.fx('SPX500_USD'); w=lambda x:np.clip(x,-3,3)
if __name__=='__main__':
    for st_ in ('us11','us12'):
        print('== 起點',st_)
        for k,tz,op,cl_ in MK:
            df=H2.loc(k,tz,op,cl_,0); D=df.index; hh={'us11':1100,'us12':1200}[st_]; T=lambda h:F.pat(SP,F.tmin(D,h,'America/New_York',-1),stale=30); us=(T(1600)/T(hh)-1)*100; own=(df.us16/df[st_]-1).values*100; b=rollb(own,us); R=own-b*us; A=(df.atr/df.o).values*100
            tw=(on(df.index,twdn).shift(1)==1).values; dn=(df.dn==1).values; o_=[]
            for m in (60,75):
                y=(df[f'm{m}']/df.o-1).values*100
                for lab,M in (('全部',np.ones(len(df),bool)),('自己季線下',dn),('台股季線下',tw)):
                    q=M&np.isfinite(R)&np.isfinite(y)&np.isfinite(us); 
                    if q.sum()<60: continue
                    r=sm.OLS(w(y[q]),sm.add_constant(np.column_stack([w((b*us)[q]),w(R[q])]))).fit(cov_type='HC1'); o_.append(f'+{m}分 {lab} n{q.sum()} 跟標普 {r.params[1]:+.3f}(t{r.tvalues[1]:.1f}) 自己多走 {r.params[2]:+.3f}(t{r.tvalues[2]:.1f})')
            g=np.isfinite(R)&np.isfinite(A); print(k,'β %.2f 多走的標準差 %.2f ATR（跟標普 %.2f）'%(np.nanmean(b),np.nanstd((R/A)[g]),np.nanstd(((b*us)/A)[g]))); [print('    ',x) for x in o_[:3]]
            # 單子：|多走|>.15/.2/.3 ATR 逆勢
            y=((df.m60-df.o)/df.atr).values; c=.0002*(df.o/df.atr).values; print('     逆著多走的部分',' ｜ '.join(f'>{th} 全 '+f(np.where((abs(R/A)>th),-np.sign(R)*y-c,np.nan))+' 季線下 '+f(np.where((abs(R/A)>th)&dn,-np.sign(R)*y-c,np.nan)) for th in (.1,.15,.2,.3)))
