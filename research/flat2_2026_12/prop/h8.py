"""H8 台指夜盤後段『自己多走的』（扣掉美股期貨同時段×β）→ 隔天 08:45～10:00 修正。
發現：UDF／UNF／SPX／NAS 2017～2023/3。驗證：NQ=F 2024/7～2026/12（沒看過的資料）。β＝過去 120 天滾動迴歸（不偷看）。"""
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/prop')
from us import *
import statsmodels.api as sm
ok=HASN&~SYN&np.isfinite(PA); UP=PC>MA60; UA=usall(); KN=np.array([d>='2017-05-16' for d in DATES]); ENDC=np.where(SETT,283,298); an=np.arange(ND)
def late_us(k,st='m90',en='e5'): x=UA[k]; return (x[en]/x[st]-1).values*100
def rollb(y,x,n=120,mn=60):
    d=pd.DataFrame({'y':np.clip(y,-4,4),'x':np.clip(x,-4,4)}); g=d.dropna(); c=g.y.rolling(n,min_periods=mn).cov(g.x)/g.x.rolling(n,min_periods=mn).var(); return c.shift(1).reindex(d.index).values
off={'m90':89,'m60':59,'m120':119,'m150':149,'m30':29}
def resid(k,st='m90',fixb=None):
    us=late_us(k,st); tx=(nC[:,-1]/nC[a,u+off[st]]-1)*100; tx=np.where(ok,tx,np.nan); b=rollb(tx,us) if fixb is None else fixb; return tx-b*us,tx,us,b
f=lambda z:(lambda z:'%4d %+.3f t%4.1f'%(len(z),z.mean(),tstat(z)) if len(z)>2 else '%d'%len(z))(z[np.isfinite(z)])
A=PA/PC*100
if __name__=='__main__':
    w=lambda x:np.clip(x,-3,3)
    print('== 迴歸：08:45→10:00 (%) ＝ b1×(β×美股後段) ＋ b2×(台指自己多走的)；β 用過去 120 天')
    for k in ('UDF','UNF','SPX','NAS','NQ'):
        R,tx,us,b=resid(k); y=(dC[:,74]/day_o-1)*100
        for lab,M in (('全部',ok),('季線下',~UP),('季線上',UP),('沒台指',NOPOS),('空手',FLAT)):
            q=M&KN&np.isfinite(R)&np.isfinite(y); 
            if q.sum()<40: continue
            r=sm.OLS(w(y[q]),sm.add_constant(np.column_stack([w((b*us)[q]),w(R[q])]))).fit(cov_type='HC1'); print(k,lab,'n',q.sum(),'β %.2f'%np.nanmean(b[q]),'跟美股 %.3f(t%.1f) 自己多走 %.3f(t%.1f)'%(r.params[1],r.tvalues[1],r.params[2],r.tvalues[2]),'多走的標準差 %.2f ATR'%np.nanstd((R/A)[q]))
    print('\n== 單子：|多走的|>門檻（ATR）就逆勢，08:45→10:00，扣成本')
    for k in ('UDF','UNF','SPX','NAS','NQ'):
        R=resid(k)[0]/A
        for th in (.1,.15,.2,.25,.3,.4):
            s=np.where(ok&KN&np.isfinite(R)&(abs(R)>th),-np.sign(R),0); z=np.where(s!=0,s*(dC[:,74]-day_o)/PA-COST*day_o/PA,np.nan); print(k,f'>{th}',' ｜ '.join(n+' '+f(z[M]) for n,M in (('全部',ok),('季線下',~UP),('季線上',UP),('沒台指',NOPOS),('空手',FLAT),('抱0050',NOPOS&~FLAT))))
