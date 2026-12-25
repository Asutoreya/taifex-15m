"""N5 夜盤改良：逐年、只用過去挑參數、成本加倍、拿掉最好 5 筆、進場延後、出場方式、週五、參考價。"""
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/prop')
from n3 import *
f=lambda z:(lambda z:'%d筆 勝%.0f%% %+.3f t%.1f'%(len(z),(z>0).mean()*100,z.mean(),tstat(z)) if len(z) else '0筆')(z[np.isfinite(z)])
MK=(('空手(隔天有開)',PF1),('抱0050(隔天有開)',P51),('沒台指(隔天有開)',PN1),('沒台指(含隔天沒開)',PN),('全部',OK))
B0=both(30,.75); 
for tg in (0.,.1,.2,.3):
    print(f'\n== 同向 gap>{tg}、開盤後>.15、30 分、停損 .75、隔天 08:45 出')
    s=sig(tg,.15,30,1); x=pnl(s,B0)
    for n,m in MK: z=x[m]; z=z[np.isfinite(z)]; print('  ',n.ljust(12),f(z),'拿掉最好5筆 %+.3f'%best5(z),'多',f(x[m&(s>0)]),'空',f(x[m&(s<0)]),'停損率 %.0f%%'%((z<-.7).mean()*100))
s=sig(0.,.15,30,1)
print('\n逐年（同向 gap>0）合計 ATR'); 
for n,m in MK: print('  ',n.ljust(12),' '.join(f'{y}:{np.nansum(pnl(s,B0)[m&(YR==y)]):+.1f}({np.isfinite(pnl(s,B0)[m&(YR==y)]).sum()})' for y in range(2017,2027)))
print('\n延後進場／成本（同向 gap>0 ／ gap>.2）')
for d in (0,1,2,3,5,10,15):
    b=both(30,.75,delay=d); print('  延後',d,'分',' ｜ '.join(n+' '+f(pnl(sig(tg,.15,30,1),b)[m]) for tg in (0.,.2) for n,m in (MK[2],MK[3],MK[4])))
b=both(30,.75,cost=.0005); print('  成本×2',' ｜ '.join(n+' '+f(pnl(sig(tg,.15,30,1),b)[m]) for tg in (0.,.2) for n,m in (MK[2],MK[3],MK[4])))
print('\n出場方式（同向 gap>0）'); FRI=PN&~NEXT1
for lab,ex in (('隔天 08:45','open'),('夜盤 04:59','ngt'),('隔天 09:15',30),('隔天 10:00',75),('隔天 11:30',165),('隔天 13:44',298)):
    b=both(30,.75,exit_=ex); x=pnl(s,b); print('  ',lab.ljust(8),' ｜ '.join(n+' '+f(x[m]) for n,m in (MK[0],MK[1],MK[2],MK[4],('沒台指且隔天沒開（週五、連假前）',FRI))))
print('\n參考價（gap 從哪裡算起；同向 >0）')
for lab,rf in (('13:45 收盤',PC),('15:00 開盤',nO[:,0]),('16:00',nO[:,60]),('17:30',nO[:,150]),('美開前 60 分',nO[a,u-60]),('昨晚 05:00',lag(NGT_C)),('今早 08:45',lag(day_o))):
    g=(o-rf)/PA; q=Q[30]; s2=np.where(OK&np.isfinite(g)&np.isfinite(q)&(abs(q)>.15)&(np.sign(g)==np.sign(q)),np.sign(q),0); s3=np.where(OK&np.isfinite(g)&np.isfinite(q)&(abs(q)>.15)&(np.sign(g)==-np.sign(q)),np.sign(q),0); print('  ',lab.ljust(10),'同向 ',' ｜ '.join(n+' '+f(pnl(s2,B0)[m]) for n,m in (MK[0],MK[1],MK[4])),' 反向 ',' ｜ '.join(n+' '+f(pnl(s3,B0)[m]) for n,m in (MK[0],MK[1],MK[4])))
print('\n逐年往前走：用過去（全部晚上）挑 (gap 門檻, 開盤後門檻, 分鐘)，隔年照做')
MMs=(15,20,30,45,60,75); BB={mm:both(mm,.75) for mm in MMs}; GR=[(tg,t0,mm) for tg in (0.,.1,.2,.3) for t0 in (0.,.05,.1,.15,.2) for mm in MMs]; X_=np.array([pnl(sig(*g,1),BB[g[2]]) for g in GR])
for crit in ('t','sum'):
    got=np.full(ND,np.nan); pick=[]
    for y in range(2019,2027):
        p=X_[:,(YR<y)]; n=np.isfinite(p).sum(1); m=np.nanmean(p,1); sc=(m/np.nanstd(p,1)*np.sqrt(n) if crit=='t' else np.nansum(p,1)); i=np.nanargmax(np.where(n>=40,sc,-9)); got[YR==y]=X_[i][YR==y]; pick.append(f'{y}:{GR[i]}')
    print('  用',crit,'挑 → 2019～2026',' ｜ '.join(n+' '+f(got[m]) for n,m in MK),'\n     ',' '.join(pick))
fx_=pnl(s,B0); print('  固定（0,.15,30）2019～2026',' ｜ '.join(n+' '+f(fx_[m&(YR>=2019)]) for n,m in MK))
