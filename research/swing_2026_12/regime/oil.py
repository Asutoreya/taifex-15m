"""油價（西德州近月期貨 CL=F，2000/8 起；之前與最後幾天用 EIA 現貨報酬接上）。① 影響力有沒有下降 ② 能不能預測台指 ③ 放進規則有沒有用（和錯開日期的油價比）。"""
from r1 import *
def load_oil():
    f=pd.read_csv(W+'yahoo_us/y_cm_oil.csv').set_index('date')['close'].astype(float); s=pd.read_csv(os.path.join(CACHE,'wti_spot.csv')); s=pd.to_numeric(s.iloc[:,1],errors='coerce').set_axis(s.iloc[:,0].astype(str)).dropna()
    # Yahoo 檔夏令時間把收盤日早標一天（週一寫成週日）→ 往後移一天，用 EIA 現貨核對
    ix=pd.to_datetime(f.index); off=np.array([(d.tz_localize('US/Eastern')+pd.Timedelta(hours=12)).dst()!=pd.Timedelta(0) for d in ix]); f.index=np.where(off,(ix+pd.Timedelta(days=1)).strftime('%Y-%m-%d'),ix.strftime('%Y-%m-%d')); f=f[~f.index.duplicated(keep='last')].sort_index()
    f[f<12]=np.nan; s[s<8]=np.nan; f=f.dropna(); s=s.dropna()          # 2020/4/20 負油價不用
    r=pd.concat([np.log(s).diff()[:f.index[0]],np.log(f).diff().iloc[1:],np.log(s).diff()[lambda x:x.index>f.index[-1]]]).dropna(); return np.exp(r.cumsum())*20,f
OIL,FUT=load_oil()
def tw(bars): i=[b['d'] for b in bars]; return pd.Series([b['c'] for b in bars],i)
def al(f,days,s=None):
    """台股日期 d ← d 以前最後一個美國收盤（嚴格早於 d）。"""
    s=OIL if s is None else s; v=f(s); k=np.searchsorted(s.index.values,np.array(days))-1; return pd.Series(np.where(k>=0,v.values[np.maximum(k,0)],np.nan),days)
if __name__=='__main__':
    print('油價',FUT.tail(3).to_dict(),'一年高低',FUT[-252:].max(),FUT[-252:].idxmax(),FUT[-252:].min(),FUT[-252:].idxmin())
    c=tw(TXS); D=list(c.index); sp=pd.Series({d:v[3] for d,v in SPX.items()}).sort_index()
    # 對齊：美國第 t 天的油價、標普 → 台指「t 之後第一個交易日」收盤對前一天收盤
    U=pd.DataFrame({'oil':OIL,'sp':sp}).dropna(); u=np.log(U).diff().dropna(); k=np.searchsorted(np.array(D),u.index.values,side='right'); ok=(k<len(D))&(k>0); u=u[ok]; k=k[ok]; t=np.log(c.values); u['tx']=t[k]-t[k-1]; u=u[~pd.Series(k,u.index).duplicated(keep='last')]
    def pc_(g):
        a=g[['oil','sp','tx']].corr().values; r=(a[0,2]-a[0,1]*a[1,2])/np.sqrt((1-a[0,1]**2)*(1-a[1,2]**2)); return a[0,1],a[0,2],r
    print('① 每年相關：油–標普同一天、油–台指隔天、扣掉標普後油–台指')
    for y,g in u.groupby(u.index.str[:4]):
        a=pc_(g); b=g[g.oil>=.04]; e=g[g.oil<=-.04]; print(y,len(g),'%.2f %.2f %.2f'%a,f"油單日漲 ≥4%：{len(b)} 次 台指隔天 {b.tx.mean()*100:+.2f}%｜跌 ≥4%：{len(e)} 次 {e.tx.mean()*100:+.2f}%")
    print('2026 每月'); 
    for y,g in u['2026':].groupby(u['2026':].index.str[:7]): print(y,len(g),'%.2f %.2f %.2f'%pc_(g),'油 %+.0f%% 台指 %+.0f%%'%((np.exp(g.oil.sum())-1)*100,(np.exp(g.tx.sum())-1)*100))
    R=u.oil.rolling(120).corr(u.tx); print('最近 120 天相關（油–台指隔天）',round(R.iloc[-1],2),'歷史最低',R.idxmin(),round(R.min(),2),'最高',R.idxmax(),round(R.max(),2)); print('R²（最近 120 天，只用油）%.0f%%，標普 %.0f%%'%(R.iloc[-1]**2*100,u.sp[-120:].corr(u.tx[-120:])**2*100))
    A=u.oil.rolling(250).corr(u.tx).abs(); print('一年相關的絕對值，每 5 年平均',{f'{y}-{y+4}':round(A[(A.index>=str(y))&(A.index<str(y+5))].mean(),2) for y in range(2000,2027,5)})
    # ② 預測
    print('② 油價先動，台指之後 10／20 天（扣掉同期平均，%）；t＝重疊修正粗估')
    fw={h:(c.shift(-h)/c-1)*100 for h in(5,10,20)}; per=[('2000–07','2000','2008'),('2008–14','2008','2015'),('2015–19','2015','2020'),('2020–25','2020','2026'),('2026','2026','2027')]
    for n,q in((1,.04),(5,.08),(20,.15),(60,.25)):
        x=al(lambda s:s/s.shift(n)-1,D)
        for nm,m in((f'油 {n} 天漲 ≥{q:.0%}',x>=q),(f'油 {n} 天跌 ≥{q:.0%}',x<=-q)):
            print(f'{nm:18s}',' '.join(f"{p}: {int((m&(m.index>=a)&(m.index<b)).sum()):3d} 天 {fw[10][m&(m.index>=a)&(m.index<b)].mean()-fw[10][(m.index>=a)&(m.index<b)].mean():+5.1f}/{fw[20][m&(m.index>=a)&(m.index<b)].mean()-fw[20][(m.index>=a)&(m.index<b)].mean():+5.1f}" for p,a,b in per))
