"""H15 四個短單有沒有隨時間變弱？（交互作用迴歸；每筆損益對年份、對『夜盤量÷日盤量』；近 4 年 vs 以前）"""
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/prop')
from h1 import *
import base_short as bs, n3 as N, statsmodels.api as sm
KN=np.array([d>='2017-05-16' for d in DATES]); an=np.arange(ND); L=(nC[:,-1]-nC[an,u+89])/PA; q=ok&KN&np.isfinite(L)
tot=np.nansum(nV,1); day=np.nansum(dV,1); dp=np.r_[np.nan,day[:-1]]; sh=pd.Series(np.where(HASN,tot/dp,np.nan)).rolling(60,min_periods=20).mean().shift(1).values; T=YR+np.array([(pd.Timestamp(d).dayofyear)/366 for d in DATES])-2022.
yy=(dC[:,74]-day_o)/PA; w=lambda x:np.clip(x,-1.5,1.5)
print('早盤修正 迴歸：早盤走勢 ＝ b1×後段 ＋ b2×後段×(年−2022) 或 ×(夜盤佔比−平均)')
for lab,M in (('全部',q),('季線下',q&~UP),('沒台指',q&NOPOS),('空手',q&FLAT)):
    for n,z in (('年',T),('夜盤佔比',sh-np.nanmean(sh[q]))):
        k=M&np.isfinite(yy)&np.isfinite(z); X_=np.column_stack([w(L[k]),w(L[k])*z[k],z[k]]); r=sm.OLS(w(yy[k]),sm.add_constant(X_)).fit(cov_type='HC1'); print('  ',lab,n,'b1 %.3f(t%.1f) 交互 %.3f(t%.1f)'%(r.params[1],r.tvalues[1],r.params[2],r.tvalues[2]))
Z={}
Z['早盤修正 >.4']=fade(L,.4,74,sl=.75); Z['早盤修正 >.5']=fade(L,.5,74,sl=.75)
rg,sg,xg,_=bs.gap10(mask=ok); z=np.full(ND,np.nan); z[rg]=xg; Z['gap10']=np.where(KN,z,np.nan); Z['gap10(2011起)']=z
nb=N.both(30,.75); Z['night 現行']=N.pnl(N.sig(0.,.15,30,0),nb); Z['夜盤同向']=N.pnl(N.sig(0.,.15,30,1),nb); Z['夜盤反向']=N.pnl(N.sig(0.,.15,30,-1),nb)
print('\n每筆損益：近年（2023～）vs 以前；對時間的斜率（每年變多少 ATR）')
for k,z in Z.items():
    o_=[]
    for lab,M in (('全部',np.ones(ND,bool)),('季線下',~UP),('沒台指',NOPOS if 'gap' in k or '早盤' in k else N.PN),('空手',FLAT if 'gap' in k or '早盤' in k else N.PF)):
        g=M&np.isfinite(z); r=sm.OLS(z[g],sm.add_constant(T[g])).fit(cov_type='HC1'); o_.append(f'{lab} 以前 '+f(z[g&(YR<2023)])+' 近年 '+f(z[g&(YR>=2023)])+' 斜率 %+.3f(t%.1f)'%(r.params[1],r.tvalues[1]))
    print(k,' ｜ '.join(o_))
