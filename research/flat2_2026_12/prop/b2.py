"""B2 10:00 的訊號大小有沒有用：依跳空、開盤後走勢分格，看 10:00→13:44 的報酬（ATR）。"""
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/w'); sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/prop')
from lib import *
import base_short as BS
ok=BS.ok; g=BS.g; q=(dC[:,74]-day_o)/PA; a=np.arange(ND); y=(dC[a,np.where(SETT,283,298)]-dO[:,75])/PA; UP=PC>MA60
D=pd.DataFrame(dict(g=g,q=q,y=y,flat=FLAT,nopos=NOPOS,dn=~UP,yr=YR,night=(NGT_C-PC)/PA))[ok]
D=D.dropna(subset=['g','q','y']); s=np.sign(D.g); D['ag']=abs(D.g); D['sq']=D.q*s; D['sy']=D.y*s
gb=[0,.1,.2,.3,.5,9]; qb=[-9,-.4,-.2,0,.1,.2,.4,9]
for lab,m in (('全部日子',D.g==D.g),('季線下',D.dn),('沒台指部位',D.nopos),('空手',D.flat)):
    d=D[m]; t=d.groupby([pd.cut(d.ag,gb),pd.cut(d.sq,qb)],observed=False).sy; print(lab,'列＝跳空大小、欄＝開盤後順著跳空走多少；值＝10:00→收盤順跳空方向的報酬（筆數）'); m_=t.mean().unstack(); n_=t.size().unstack(); print((m_.round(2).astype(str)+'('+n_.astype(str)+')').to_string())
import statsmodels.api as sm
D['nm']=D.night.fillna(0); D['nmr']=np.clip(D.nm,-2,2)
for lab,m in (('全部',D.g==D.g),('季線下',D.dn),('沒台指',D.nopos),('空手',D.flat)):
    d=D[m]; X_=pd.DataFrame(dict(gap=np.clip(d.g,-1.5,1.5),q=np.clip(d.q,-1.5,1.5),same=np.where((np.sign(d.g)==np.sign(d.q))&(d.ag>.1),np.sign(d.g),0),night=d.nmr)); r=sm.OLS(np.clip(d.y,-2,2),sm.add_constant(X_)).fit(cov_type='HC1'); print(lab,len(d),'係數',r.params.round(3).to_dict(),'t',r.tvalues.round(1).to_dict())
