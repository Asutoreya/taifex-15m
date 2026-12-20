exec(open('nq6.py').read().split("print('=====')")[0].replace("exec(open('nq4.py')","exec(open('nq4.py')"))
exec(open('nq6.py').read().split("print('=====')")[1].split("print('美國帳戶")[0])
print('=====')
cc=np.array([b['c'] for b in NQ]); MA={n:np.array([cc[max(0,i-n+1):i+1].mean() if i>=n-1 else np.nan for i in range(N)]) for n in (100,150,200)}
sigma=np.where(np.isnan(sig20),np.inf,sig20)
rows=[]
for tv in (0.3,0.4,0.5):
    for n in (100,150,200):
        for bu,bd in ((0,0),(.01,.02),(.02,.03)):
            w=np.minimum(2,tv/sigma)*hyst(MA[n],bu,bd)
            a=bt(w,'2018-08-09','2026-12-11'); b_=bt(w,'2010-01-04','2026-12-11'); c_=bt(w,'1990-01-02','2026-12-11')
            eu=a['eq']; en=np.array([eu[max(bisect.bisect_right(DUn,d)-1,0)] for d in DS_]); rn_=np.r_[0,np.diff(en)/en[:-1]]
            cb=np.cumprod(1+0.5*rs+0.5*rn_); r_=np.diff(np.log(cb)); ddc=(cb/np.maximum.accumulate(cb)-1).min()*100
            rows.append((a['cagr'],a['dd'],a['sh'],b_['cagr'],b_['dd'],c_['cagr'],c_['dd'],r_.mean()/r_.std()*np.sqrt(252),ddc))
R=np.array(rows)
P=lambda k,p:np.percentile(R[:,k],p)
print('那斯達克趨勢規則 27 組鄰近參數（波動目標 30/40/50% × 均線 100/150/200 × 進出緩衝）：中位（最差～最好）')
print(f'  2018/8～：年化 {P(0,50):.1f}%（{R[:,0].min():.1f}～{R[:,0].max():.1f}）回檔 {P(1,50):.1f}%（最差 {R[:,1].min():.1f}）Sharpe {P(2,50):.2f}（{R[:,2].min():.2f}～{R[:,2].max():.2f}）')
print(f'  2010～：年化 {P(3,50):.1f}% 回檔 {P(4,50):.1f}%（最差 {R[:,4].min():.1f}）')
print(f'  1990～：年化 {P(5,50):.1f}% 回檔 {P(6,50):.1f}%（最差 {R[:,6].min():.1f}）')
print(f'  美國帳戶費半規則＋那斯達克各半：Sharpe 中位 {P(7,50):.2f}（最差 {R[:,7].min():.2f}；只做費半 0.80），回檔 中位 {P(8,50):.1f}%（最差 {R[:,8].min():.1f}；只做費半 −48.6%）')
import csv as _c
fx=[r for r in _c.DictReader(open(W+'yahoo_us/y_fx_twd.csv')) if r['close']]; print('USD/TWD',fx[-1]['date'],fx[-1]['close'])
