"""C8 早盤逆著美股後段走勢（美開 90 分 → 收盤 的走勢，08:45 逆勢做到 09:15／10:00）；C9 台積電期（CDF）對台指的日內相對跳空＋確認、日線相對動能／反轉。"""
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/prop')
from lib import *
a=np.arange(ND); u=np.where(DST,390,450); cl=np.where(DST,779,839); ok=HASN&~SYN&np.isfinite(PA); UP=PC>MA60
f=lambda z:(lambda z:'%d %+.3f t%.1f'%(len(z),z.mean(),tstat(z)) if len(z)>2 else '%d'%len(z))(z[np.isfinite(z)])
for lab,x in (('美開+90→美收',(nC[a,cl]-nC[a,u+89])/PA),('美收前60分',(nC[a,cl]-nC[a,cl-60])/PA),('美開+90→05:00',(nC[:,-1]-nC[a,u+89])/PA),('美開→美收',(nC[a,cl]-nO[a,u])/PA),('05:00→08:45',(day_o-nC[:,-1])/PA)):
    for th in (.1,.2,.4):
        for e in (29,74):
            y=(dC[:,e]-dO[:,1])/PA; s=-np.sign(x)*(abs(x)>th); z=np.where(ok&(s!=0),s*y-COST*day_o/PA,np.nan); print(lab,f'>{th} 08:46 逆勢 → {"09:15" if e==29 else "10:00"}','全部',f(z),'季線下',f(z[~UP]),'沒台指',f(z[NOPOS]),'空手',f(z[FLAT]))
print('\n== 台積電期 − 台指（CDF 2011～2023/3）')
C,T=prod('CDF'),prod('TX'); tick=np.where(C.PC0<50,.05,np.where(C.PC0<100,.1,np.where(C.PC0<500,.5,1.)))/C.PC0; cst=tick*1.0+.0002+.00025
rr=C.RC-T.RC; sd=pd.Series(rr).rolling(20,min_periods=15).std().shift(1).values
g=(C.OP/C.PC0-1)-(T.OP/T.PC0-1)
for k in (29,74):
    q=(C.dC[:,k]/C.OP-1)-(T.dC[:,k]/T.OP-1); y=(C.dC[:,283]/C.dB[:,k+1]-1)-(T.dC[:,283]/T.dB[:,k+1]-1)
    for th in (.2,.5,1.):
        for same in (1,-1):
            s=np.where((abs(g/sd)>th)&(np.sign(q)==same*np.sign(g)),np.sign(q),0); m=(s!=0)&np.isfinite(y)&np.isfinite(sd); z=(s*y/sd); n=((s*y-cst)/sd); print(f'相對跳空>{th}σ 確認到欄{k}','同向' if same==1 else '反向','毛',f(z[m]),'淨',f(n[m]),'季線下 毛',f(z[m&~UP]),'空手 毛',f(z[m&FLAT]))
D=pd.Series(rr,index=pd.to_datetime(DATES)).dropna(); D=D[D.index>='2011']; D=D[D.abs()<.1]; dn=pd.Series(~UP,index=pd.to_datetime(DATES)).reindex(D.index).values; fl=pd.Series(FLAT,index=pd.to_datetime(DATES)).reindex(D.index).values
sh=lambda y:'%+.2f'%(y.mean()/y.std()*252**.5) if len(y)>30 else 'na'
for n in (1,3,5,10,20,60,120,250):
    p=np.sign(D.rolling(n).sum()).shift(1); y=(p*D-p.diff().abs()*.0011).dropna(); g_=(p*D).reindex(y.index); q=D.index.isin(y.index); print(f'台積電−台指 {n}日動能 毛 全',sh(g_),'季線下',sh(g_[dn[q]]),'空手',sh(g_[fl[q]]),'｜淨 全',sh(y),'季線下',sh(y[dn[q]]),'空手',sh(y[fl[q]]))
