from masks import *
v=pd.read_csv('/home/claude/miyuz/taifex-vix/data/vix_txo_daily.csv',encoding='utf-8-sig'); v['d']=pd.to_datetime(v.trade_date); v=v.set_index('d')
tx=pd.read_pickle('tx.pkl'); s=load_state()
r=np.log1p(tx.r.fillna(0)); 
out=pd.DataFrame({'iv7':v.vix7,'iv14':v.vix14,'iv30':v.vix30}).dropna()
for n,k in((5,'rv7'),(10,'rv14'),(21,'rv30')): out[k]=(np.sqrt((r**2).rolling(n).sum().shift(-n)*252/n)*100).reindex(out.index)
# 狀態：隔天的狀態（今天收盤賣、明天起算）
st=s.reindex(tx.index)[['flat','etf','fut']].shift(-1).reindex(out.index)
out=out.join(st)
pd.set_option('display.width',200)
for nm,g in(('全部',out),('空手',out[out.flat==True]),('0050',out[out.etf==True]),('有部位',out[out.fut==True])):
    print(nm,len(g),'IV7 %.1f RV %.1f 比%.2f｜IV14 %.1f RV %.1f 比%.2f｜IV30 %.1f RV %.1f 比%.2f'%(g.iv7.mean(),g.rv7.mean(),(g.iv7**2).mean()/(g.rv7**2).mean(),g.iv14.mean(),g.rv14.mean(),(g.iv14**2).mean()/(g.rv14**2).mean(),g.iv30.mean(),g.rv30.mean(),(g.iv30**2).mean()/(g.rv30**2).mean()), 'IV>RV 比例 %.0f%% %.0f%%'%((g.iv7>g.rv7).mean()*100,(g.iv14>g.rv14).mean()*100))
for y,g in out.groupby(out.index.year): print(y,'IV7 %.1f RV7 %.1f IV30 %.1f RV30 %.1f'%(g.iv7.mean(),g.rv7.mean(),g.iv30.mean(),g.rv30.mean()))
