"""H10 早盤修正的獨立樣本：歐洲五個指數（英 法 荷 2005～2020/5 OANDA；德 歐洲50 2010/11～2018 HistData）。
先寫：如果原因是『本地法人下班後、量薄時段過頭，隔天本地人回來修正』，歐股收盤後（紐約 11:00／12:00→16:00）的大走勢，隔天當地開盤 60～75 分應該也會拉回。
參數沿用台指／日澳那組（起點 us11、us12；門檻 .2～.5；出場 30～120 分），不另外挑。扣 0.02%。"""
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/prop')
from h1 import *
import fx as F, h2 as H2, glob
from c3 import on,twdn
def hist(k):
    f=CA+f'fx_{k}.npz'
    if not os.path.exists(f):
        D=[]
        for p in sorted(glob.glob(f'/home/user/futuresharks/financial-data/pyfinancialdata/data/stocks/histdata/{k}/*.csv')): D.append(pd.read_csv(p,sep=';',header=None,names=['t','o','h','l','c','v']))
        d=pd.concat(D); t=pd.to_datetime(d.t,format='%Y%m%d %H%M%S',errors='coerce')+pd.Timedelta(hours=5); d['tt']=t.values.astype('datetime64[m]').astype(np.int64); d=d[t.notna().values].sort_values('tt').drop_duplicates('tt'); np.savez(f,t=d.tt.values,o=d.o.values,h=d.h.values,l=d.l.values,c=d.c.values,v=d.v.values)
MK=(('UK100_GBP','Europe/London',800,1630),('FR40_EUR','Europe/Paris',900,1730),('NL25_EUR','Europe/Amsterdam',900,1730),('GRXEUR','Europe/Berlin',900,1730),('ETXEUR','Europe/Berlin',900,1730),('JP225_USD','Asia/Tokyo',900,1500),('AU200_AUD','Australia/Sydney',1000,1600))
G2=[(st,th,m) for st in ('us11','us12') for th in (.2,.3,.4,.5) for m in (30,45,60,75,90,120)]
if __name__=='__main__':
    for k in ('GRXEUR','ETXEUR'): hist(k)
    for k,tz,op,cl_ in MK:
        df=H2.loc(k,tz,op,cl_,0); 
        # 歐洲：前一天美股時段屬於「前一個日曆日」——loc 的 us11/us16 已是 -1 天（當地日期），正確
        tw=(on(df.index,twdn).shift(1)==1).values; dn=(df.dn==1).values; c=.0002*(df.o/df.atr).values; Z=[]
        for st,th,m in G2:
            x=((df.us16-df[st])/df.atr).values; y=((df[f'm{m}']-df.o)/df.atr).values; s=np.where(abs(x)>th,-np.sign(x),0); Z.append(np.where((s!=0)&np.isfinite(y)&np.isfinite(x),s*y-c,np.nan))
        Z=np.array(Z); i0=G2.index(('us11',.4,75)); i1=G2.index(('us11',.4,60)); print('==',k,df.index[0].date(),df.index[-1].date(),len(df),'天；成本約 %.3f ATR'%np.nanmedian(c))
        for lab,M in (('全部',np.ones(len(df),bool)),('自己季線下',dn),('台股季線下',tw),('季線上',~dn)):
            a_=np.array([np.nanmean(z[M]) for z in Z]); t_=np.array([tstat(z[M]) for z in Z]); print('  ',lab.ljust(6),'48 組 平均中位 %+.3f 正 %.0f%% t中位 %.2f ｜ 指定組(us11,.4,60分) %s ｜ (75分) %s'%(np.median(a_),(a_>0).mean()*100,np.median(t_),f(Z[i1][M]),f(Z[i0][M])))
