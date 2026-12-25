"""完全空手時買／賣選擇權：用 7 天、14 天、30 天 VIX 估平價跨式的價格，抱到期（近似），看賺賠。"""
from masks import *
v=pd.read_csv('/home/claude/miyuz/taifex-vix/data/vix_txo_daily.csv',encoding='utf-8-sig'); v['d']=pd.to_datetime(v.trade_date); v=v.set_index('d'); tx=pd.read_pickle('tx.pkl'); s=load_state(); c=np.cumprod(1+tx.r.fillna(0)); st=s.reindex(tx.index)[['flat','etf','fut']].shift(-1)
rng=np.random.default_rng(3)
for nm,col,h in(('1 週','vix7',5),('2 週','vix14',10),('1 個月','vix30',21)):
    iv=v[col].dropna()/100; fut=(c.shift(-h)/c-1).reindex(iv.index); prem=.798*iv*np.sqrt(h/252); pl=(fut.abs()-prem); q=pl/prem; ok=pl.notna(); 
    for k in('flat','etf','fut'):
        m=(st[k].reindex(iv.index)==True)&ok; x=q[m]; ix_=np.arange(len(q))[m.values]
        # 不重疊取樣：每 h 天取一筆，h 種起點平均
        t=[]; 
        for o in range(h): y=x.values[(ix_%h)==o]; t.append(y.mean()/y.std()*len(y)**.5 if len(y)>4 else np.nan)
        print(nm,dict(flat='完全空手',etf='抱0050',fut='有台指')[k],'天數',len(x),'買跨式賺賠/權利金 平均%+.0f%% 中位%+.0f%% 勝率%.0f%%'%(x.mean()*100,x.median()*100,(x>0).mean()*100),'不重疊 t 平均%.2f'%np.nanmean(t),'拿掉最好5%%：%+.0f%%'%(x[x<x.quantile(.95)].mean()*100))
