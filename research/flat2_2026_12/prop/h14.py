"""H14 早盤修正會不會正在失效？理由是『後半夜量薄』；如果夜盤量越來越大，優勢應該會變小。看逐年的後段成交量佔比，和『量薄／量厚』分組的結果。"""
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/prop')
from h1 import *
KN=np.array([d>='2017-05-16' for d in DATES]); an=np.arange(ND); L=(nC[:,-1]-nC[an,u+89])/PA; q=ok&KN&np.isfinite(L)
cv=np.cumsum(nV,axis=1); late=cv[:,-1]-cv[an,u+89]; tot=cv[:,-1]; day=np.nansum(dV,axis=1); dprev=np.r_[np.nan,day[:-1]]; sh=late/dprev; med=pd.Series(np.where(q,sh,np.nan)).rolling(120,min_periods=40).median().shift(1).values; rel=sh/med
z=fade(L,.4,74,sl=.75); z3=fade(L,.3,74,sl=.75); z5=fade(L,.5,74,sl=.75)
print('逐年：後段（美開+90→05:00）成交量 ÷ 前一個日盤成交量、整個夜盤÷日盤、後段走勢的標準差（ATR）、|L|>.4 的天數、修正單平均（全部／季線下／季線上／空手）、早盤修正的迴歸係數')
import statsmodels.api as sm
for y in range(2017,2027):
    m=q&(YR==y); yy=(dC[:,74]-day_o)/PA; k=m&np.isfinite(yy); r=sm.OLS(np.clip(yy[k],-1.5,1.5),sm.add_constant(np.clip(L[k],-1.5,1.5))).fit(cov_type='HC1')
    print(y,'%.2f %.2f %.2f'%(np.nanmedian(sh[m]),np.nanmedian((tot/dprev)[m]),np.nanstd(L[m])),(abs(L[m])>.4).sum(),'｜',f(z[m]),'｜',f(z[m&~UP]),'｜',f(z[m&UP]),'｜',f(z[m&FLAT]),'｜係數 %.3f(t%.1f)'%(r.params[1],r.tvalues[1]))
print('後段量相對平常（自己過去 120 天中位數）：'); 
for lab,m in (('量比平常少 (<.9)',rel<.9),('0.9～1.3',(rel>=.9)&(rel<1.3)),('1.3～2',(rel>=1.3)&(rel<2)),('≥2',rel>=2)): print('  ',lab,'｜'.join(n+' '+f(z[m&g]) for n,g in (('全部',q),('季線下',q&~UP),('季線上',q&UP),('沒台指',q&NOPOS),('空手',q&FLAT))))
print('每單位成交量走多遠（|L| ÷ 相對量）高低：'); eff=abs(L)/rel; e_=np.nanmedian(eff[q&(abs(L)>.4)])
for lab,m in (('走很遠但量不大',eff>e_),('量大才走遠',eff<=e_)): print('  ',lab,'｜'.join(n+' '+f(z[m&g]) for n,g in (('全部',q),('17-21',q&(YR<=2021)),('22-26',q&(YR>=2022)),('季線下',q&~UP),('沒台指',q&NOPOS),('空手',q&FLAT))))
print('三個門檻近年（2023～2026）：'); 
for th,zz in ((.3,z3),(.4,z),(.5,z5)): print('  >',th,'｜'.join(n+' '+f(zz[g&(YR>=2023)]) for n,g in (('全部',q),('季線下',q&~UP),('季線上',q&UP),('沒台指',q&NOPOS),('空手',q&FLAT),('抱0050',q&NOPOS&~FLAT))))
print('滾動 100 筆平均（>.4 全部）：',end=''); v=z[np.isfinite(z)]; d=[DATES[i] for i in np.flatnonzero(np.isfinite(z))]; print(' '.join(f'{d[i]}:{v[i-99:i+1].mean():+.3f}' for i in range(99,len(v),35)))
