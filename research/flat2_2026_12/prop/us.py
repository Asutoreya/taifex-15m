"""美股指數期貨（那斯達克 100 為主）在『台指夜盤那一晚』幾個時點的價格：美開(9:30 NY)、美開+30、美開+90（11:00 NY）、05:00、08:45、隔天 10:00。
三段來源：OANDA NAS100 CFD（2017/5～2020/5）、期交所 UNF（2019/9～2023/3）、UDF（2017/5～2023/3，道瓊）、NQ=F 60 分K（2024/7/22～2026/12/11，時間＝K棒開始，台北）。
每個來源各自成一欄 dict(name)->DataFrame(index=交易日 row, 欄 m90,p0500,p0845,p1345prev)。報酬都用同一來源內相除。"""
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/prop')
from lib import *
import fx as F
a=np.arange(ND); u=np.where(DST,390,450)
def tpe(row_dates,hh,mm,dayoff): return [ (pd.Timestamp(d)+pd.Timedelta(days=dayoff,hours=hh,minutes=mm)) for d in row_dates]
def oanda(k='NAS100_USD'):
    X_=F.fx(k); g=lambda D,h,off:F.pat(X_,F.tmin(D,h,'Asia/Taipei',off),stale=60); D=pd.DatetimeIndex(PREVD); T=pd.DatetimeIndex(DATES)
    o=np.where(DST,0,0); r={}
    r['pc']=g(D,1345,0); r['o']=np.where(DST,g(D,2130,0),g(D,2230,0)); r['m30']=np.where(DST,g(D,2200,0),g(D,2300,0)); r['m60']=np.where(DST,g(D,2230,0),g(D,2330,0)); r['m90']=np.where(DST,g(D,2300,0),g(D,0,1)); r['m120']=np.where(DST,g(D,2330,0),g(D,30,1)); r['m150']=np.where(DST,g(D,0,1),g(D,100,1)); r['e5']=g(D,500,1); r['e845']=g(T,845,0); r['e10']=g(T,1000,0); return pd.DataFrame(r)
def taifex(k):
    q=prod(k); r={}; n=q.nC; ok=q.HN; cx=lambda off:np.where(ok,n[a,u+off-1],np.nan); r['pc']=q.PC0; r['o']=np.where(ok,q.nB[a,u],np.nan); r['m30']=cx(30); r['m60']=cx(60); r['m90']=cx(90); r['m120']=cx(120); r['m150']=cx(150); r['e5']=np.where(ok,n[:,-1],np.nan); r['e845']=q.OP; r['e10']=q.dC[:,74]; return pd.DataFrame(r).astype(float)
def nq60():
    h=pd.read_csv('/home/user/taifex-15m/data/hist/nq_60m.csv',parse_dates=['time']); h=h[(h.time.dt.minute==0)].drop_duplicates('time').set_index('time'); op=h.open; cl=h.close
    def at(ts):   # 某整點的價格＝那根K棒的開盤；沒有就用前一根收盤（2 小時內）
        t=pd.DatetimeIndex(ts); x=op.reindex(t).values; b=cl.reindex(t-pd.Timedelta(hours=1)).values; b2=cl.reindex(t-pd.Timedelta(hours=2)).values; return np.where(np.isfinite(b),b,np.where(np.isfinite(x),x,b2))
    D=pd.DatetimeIndex(PREVD); T=pd.DatetimeIndex(DATES); H=pd.Timedelta; g=lambda d,m:at(d+H(minutes=m)); r={}
    r['pc']=g(D,14*60); r['o']=np.where(DST,np.nan,np.nan); r['m30']=np.where(DST,g(D,22*60),g(D,23*60)); r['m60']=np.nan; r['m90']=np.where(DST,g(D,23*60),g(D,24*60)); r['m120']=np.nan; r['m150']=np.where(DST,g(D,24*60),g(D,25*60)); r['e5']=g(D,29*60); r['e845']=g(T,9*60); r['e10']=g(T,10*60); return pd.DataFrame(r)
def usall():
    f=CA+'usall.pkl'
    if os.path.exists(f): return pd.read_pickle(f)
    d={'NAS':oanda('NAS100_USD'),'SPX':oanda('SPX500_USD'),'UNF':taifex('UNF'),'UDF':taifex('UDF'),'NQ':nq60()}; pd.to_pickle(d,f); return d
if __name__=='__main__':
    d=usall(); 
    for k,x in d.items(): q=x.m90.notna()&x.e5.notna(); print(k,int(q.sum()),DATES[np.flatnonzero(q)[0]],DATES[np.flatnonzero(q)[-1]],'後段走勢 標準差%%%.2f'%((x.e5/x.m90-1)[q].std()*100))
    r=pd.DataFrame({k:(x.e5/x.m90-1)*100 for k,x in d.items()}); r['TX']=(nC[:,-1]/nC[a,u+89]-1)*100; print(r.corr().round(2)); print(r.notna().groupby(YR).sum())
