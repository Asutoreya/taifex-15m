"""H2 「美股後段大走勢 → 隔天早盤拉回」在別的市場：日經、澳洲（OANDA 1 分K 到 2020/5）、期交所電子期／東證／美股期；以及台指本身的迴歸（跳空、後段走勢同時放進去）。"""
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/prop')
from h1 import *
import fx as F
import statsmodels.api as sm
def reg():
    print('== 台指迴歸：08:45→10:00（ATR）＝ b1×跳空(05:00→08:45) ＋ b2×後段走勢(美開+90→05:00) ＋ b3×前段(13:45→美開+90)')
    gp=(day_o-nC[:,-1])/PA; lt=(nC[:,-1]-nC[a,u+89])/PA; er=(nC[a,u+89]-PC)/PA
    for lab,m in (('全部',ok),('17-21',YR<=2021),('22-26',YR>=2022),('季線下',~UP),('季線上',UP),('沒台指',NOPOS),('空手',FLAT)):
        for e,en in ((59,'09:45'),(74,'10:00'),(298,'13:44')):
            y=(dC[np.arange(ND),np.minimum(e,ENDC)]-day_o)/PA; q=ok&m&np.isfinite(y)&np.isfinite(gp)&np.isfinite(lt)&np.isfinite(er); w=lambda x:np.clip(x,-1.5,1.5); r=sm.OLS(w(y[q]),sm.add_constant(np.column_stack([w(gp[q]),w(lt[q]),w(er[q])]))).fit(cov_type='HC1'); print(lab.ljust(5),en,'n',q.sum(),'跳空 %.3f(t%.1f) 後段 %.3f(t%.1f) 前段 %.3f(t%.1f)'%(r.params[1],r.tvalues[1],r.params[2],r.tvalues[2],r.params[3],r.tvalues[3]))
    print('\n== 日經、澳洲：後段＝紐約 11:00→收盤 16:00（台北 05:00 前後）；當地開盤進、+45/+60/+75 分出；門檻用自己的 20 日 ATR')

def loc(k,tz,op,cl_,off):
    X_=F.fx(k); D=pd.date_range('2006-01-02','2020-05-15',freq='B'); T=lambda h,t,o=0:F.pat(X_,F.tmin(D,h,t,o),stale=30)
    df=pd.DataFrame(dict(us930=T(930,'America/New_York',-1),us11=T(1100,'America/New_York',-1),us12=T(1200,'America/New_York',-1),us13=T(1300,'America/New_York',-1),us16=T(1600,'America/New_York',-1),ny17=T(1659,'America/New_York',-1),o=T(op,tz),pc=T(cl_,tz,-1)),index=D)
    for m in (15,30,45,60,75,90,120,180): h=op//100*60+op%100+m; df[f'm{m}']=T(h//60*100+h%60,tz)
    df['c']=T(cl_,tz); df=df[df.c.notna()&df.o.notna()&(df.index.dayofweek>=0)]; hl=(df[['o','m30','m60','m90','m180','c']].max(axis=1)-df[['o','m30','m60','m90','m180','c']].min(axis=1)); tr=pd.concat([hl,(df.c-df.c.shift()).abs()],axis=1).max(axis=1)*1.25; df['atr']=tr.rolling(20,min_periods=15).mean().shift(1); df['dn']=(df.c<df.c.rolling(60).mean()).shift(1); return df
from c3 import on,twdn
if __name__=='__main__':
  reg()
  for k,tz,op,cl_ in (('JP225_USD','Asia/Tokyo',900,1500),('AU200_AUD','Australia/Sydney',1000,1600)):
      df=loc(k,tz,op,cl_,0); tw=(on(df.index,twdn).shift(1)==1).values; dn=(df.dn==1).values; print(k,df.index[0].date(),df.index[-1].date(),len(df))
      for st in ('us930','us11','us12','us13'):
          x=((df.us16-df[st])/df.atr).values
          for th in (.2,.3,.4,.6):
              o_=[]
              for m in (30,60,75):
                  y=((df[f'm{m}']-df.o)/df.atr).values; s=np.where(abs(x)>th,-np.sign(x),0); q=(s!=0)&np.isfinite(y)&np.isfinite(x); z=s*y; o_.append(f'+{m}分 全 '+f(z[q])+' 自己季線下 '+f(z[q&dn])+' 台股季線下 '+f(z[q&tw]))
              print('  ',st,f'>{th}',' ｜ '.join(o_))
