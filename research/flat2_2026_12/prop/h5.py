"""H5 早盤修正和 gap10、night 的重疊；10:00 之後怎麼接；樣本外（日、澳 2017/5 以前）；用日澳挑參數。"""
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/prop')
from h3 import *
import h2 as H2, base_short as bs, n3 as N
from c3 import on,twdn
print('== 日、澳：只看 2017/5/15 以前（和台指樣本不重疊），扣 0.02%')
G2=[(st,th,m) for st in ('us11','us12') for th in (.2,.3,.4,.5) for m in (30,45,60,75,90,120)]; Zs={}
for k,tz,op,cl_ in (('JP225_USD','Asia/Tokyo',900,1500),('AU200_AUD','Australia/Sydney',1000,1600)):
    df=H2.loc(k,tz,op,cl_,0); tw=(on(df.index,twdn).shift(1)==1).values; dn=(df.dn==1).values; old=np.asarray(df.index<'2017-05-16')
    c=.0002*(df.o/df.atr).values; Z=[]
    for st,th,m in G2:
        x=((df.us16-df[st])/df.atr).values; y=((df[f'm{m}']-df.o)/df.atr).values; s=np.where(abs(x)>th,-np.sign(x),0); Z.append(np.where((s!=0)&np.isfinite(y)&np.isfinite(x),s*y-c,np.nan))
    Z=np.array(Z); Zs[k]=(Z,df.index,dn,tw)
    for lab,M in (('舊 全部',old),('舊 自己季線下',old&dn),('舊 台股季線下',old&tw),('新 全部',~old),('新 台股季線下',~old&tw)):
        a_=np.array([np.nanmean(z[M]) for z in Z]); t_=np.array([tstat(z[M]) for z in Z]); print('  ',k,lab,'48 組：平均的中位 %+.3f、正的比例 %.0f%%、t 中位 %.2f、筆數中位 %d'%(np.median(a_),(a_>0).mean()*100,np.median(t_),np.median(np.isfinite(Z[:,M]).sum(1))))
print('== 用日澳（台股季線下，全部年份）挑出來最好的參數 → 對應到台指')
T=np.array([[tstat(z[tw]) for z in Zs[k][0]] for k,tw in ((k,Zs[k][3]) for k in Zs)]).mean(0); top=np.argsort(-T)[:6]; print('  ',[(G2[i],round(T[i],2)) for i in top])
print('\n== 和 gap10 的關係（台指 2017/5 起）')
x=LATE[90]; s1=np.where(ok&KN&np.isfinite(x)&(abs(x)>.4),-np.sign(x),0); rg,sg,xg,Rg=bs.gap10(mask=ok); s2=np.zeros(ND); s2[rg]=sg; gx=np.full(ND,np.nan); gx[rg]=xg
e=np.arange(ND); y1=(dC[:,74]-day_o)/PA; y2=(dC[e,ENDC]-dO[:,75])/PA
for lab,M in (('全部',ok&KN),('沒台指',NOPOS&KN),('空手',FLAT&KN),('季線下',~UP&KN)):
    q=M&(s1!=0); print(lab,'修正單',f((s1*y1-CST)[q]),'｜10:00→13:44 照修正方向：gap10 同向',f((s1*y2)[q&(s2==s1)]),'gap10 反向',f((s1*y2)[q&(s2==-s1)]),'沒有 gap10',f((s1*y2)[q&(s2==0)]),'｜gap10 單：前晚有大走勢且同向修正',f(gx[M&(s2==s1)&(s1!=0)]),'和修正反向',f(gx[M&(s2==-s1)&(s1!=0)]),'前晚沒大走勢',f(gx[M&(s2!=0)&(s1==0)]))
print('\n== 和 night 單的關係：night 抱到 08:45，修正單同一時間進')
for lab,M in (('空手',N.PF1),('沒台指',N.PN)):
    ns=N.sig(0.,.15,30,0); nb=N.both(30,.75); nx=N.pnl(ns,nb); q=M&(s1!=0); print(lab,'有 night 單且有修正單',int((q&(ns!=0)).sum()),'天；方向相反（night 賺到大走勢）',int((q&(ns==-s1)).sum()),'；night 損益',f(nx[q&(ns!=0)]),'修正單損益',f((s1*y1-CST)[q&(ns!=0)]),'相關 %.2f'%np.corrcoef(nx[q&(ns!=0)],(s1*y1-CST)[q&(ns!=0)])[0,1])
    c=pd.DataFrame({'gap10':gx,'night':nx,'fade':np.where(s1!=0,s1*y1-CST,np.nan)})[M]; print('   有單日的損益相關\n',c.fillna(0).corr().round(2).to_string())
