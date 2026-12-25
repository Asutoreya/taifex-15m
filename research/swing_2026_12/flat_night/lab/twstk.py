"""台股防禦股、高股息、債券 ETF、黃金 ETF、反1 在完全空手時的表現（還原價、含來回成本）。"""
from masks import *
import glob,os
s=load_state(); tx=pd.read_pickle('tx.pkl'); tw,up=tw_ma(60); R={}
# FinMind 價格＋配息自己還原（Yahoo 的還原有錯）
def fm(sym):
    for g in('adj_1','adj_2','adj_3'):
        p=W+f'{g}/fm_px_{sym}.csv'
        if os.path.exists(p):
            x=pd.read_csv(p); x['date']=pd.to_datetime(x.date); x=x[x.close>0].drop_duplicates('date').set_index('date').sort_index(); q=W+f'{g}/fm_divres_{sym}.csv'; r=x.close/x.close.shift(1)-1
            if os.path.exists(q):
                d=pd.read_csv(q); d['date']=pd.to_datetime(d.date); d=d.set_index('date')
                for t,row in d.iterrows():
                    if t in x.index:
                        try: r[t]=x.close[t]/float(row['reference_price'])-1
                        except Exception: pass
            return r,x
nm={'0050':'0050','0056':'高股息0056','00713':'低波高息','00878':'永續高息','2412':'中華電','3045':'台灣大','4904':'遠傳','1216':'統一','2912':'統一超','2886':'兆豐','2892':'第一金','5880':'合庫','2884':'玉山','2330':'台積電','2317':'鴻海','2454':'聯發科','00679B':'20年美債ETF','00687B':'國泰20年美債','00719B':'1-3年美債','00864B':'0-1年美債','00635U':'黃金ETF','00632R':'0050反1'}
for k in nm:
    z=fm(k)
    if z is None: print('沒有',k); continue
    r,x=z; big=r[abs(r)>.12]; 
    if len(big): print(k,'異常',big.round(3).to_dict())
    R[k]=r.where(abs(r)<.12,0)
R=pd.DataFrame(R); R.to_pickle('twstk.pkl'); T=tx.r
f=lambda x:'%6.1f%% Sh%5.2f n%d'%(x.mean()*25200,x.mean()/x.std()*252**.5,len(x)) if len(x)>30 else 'n%d'%len(x)
fl=on(R.index,s.flat.astype(float)).fillna(0)==1; et=on(R.index,s.etf.astype(float)).fillna(0)==1; new=R.index>='2015-06-15'; u=on(R.index,up.astype(float)); old=(R.index>='2003')&(R.index<'2015-06-15')
def beta(k):
    x=pd.concat([R[k],T],axis=1).dropna(); c=x.iloc[:,0].rolling(250).cov(x.iloc[:,1]); v=x.iloc[:,1].rolling(250).var(); return (c/v).shift(1)
rows=[]
for k in R:
    a=(R[k]-beta(k)*T).dropna(); g=lambda m,z:f(z[pd.Series(m,index=R.index).reindex(z.index).fillna(False).values]); r=R[k].dropna(); rows.append((nm[k],g(fl&new,r),g(old&(u==0),r),g(et&new,r),'扣掉大盤:',g(fl&new,a),g(old&(u==0),a)))
print(pd.DataFrame(rows,columns=['標的','完全空手','舊季線下','抱0050時','','扣大盤 空手','扣大盤 舊季線下']).to_string())
