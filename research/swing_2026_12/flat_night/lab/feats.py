"""台股籌碼、選擇權、美股、匯率…等特徵，索引＝台股日期 D（只用 D 前一個交易日以前的資料，D 日 08:45 前都已公布）。"""
from masks import *
import csv
sys_path=None
def tw_feats():
    R=REPO; f={}
    x=pd.read_csv(W+'fm_spot/fm_spot_inst.csv'); x['net']=x.buy-x.sell; p=x.pivot_table(index='date',columns='name',values='net',aggfunc='sum'); print('現貨法人',list(p.columns)); 
    gx=x.pivot_table(index='date',columns='name',values='buy',aggfunc='sum'); 
    fo=[c for c in p.columns if 'Foreign_Investor' in c or '外資' in c]; tr=[c for c in p.columns if 'Trust' in c or '投信' in c]; de=[c for c in p.columns if 'Dealer' in c or '自營' in c]
    f['外資現貨']=('flow',p[fo].sum(axis=1)); f['投信現貨']=('flow',p[tr].sum(axis=1)); f['自營現貨']=('flow',p[de].sum(axis=1)); f['三大法人現貨']=('flow',p['total'] if 'total' in p else p.sum(axis=1))
    m=pd.read_csv(W+'fm_margin/fm_margin.csv'); q=m.pivot_table(index='date',columns='name',values='TodayBalance',aggfunc='last'); print('融資券',list(q.columns))
    f['融資餘額']=('lvl%',q['MarginPurchaseMoney'] if 'MarginPurchaseMoney' in q else q.iloc[:,0]); 
    if 'ShortSale' in q: f['融券餘額']=('lvl%',q['ShortSale']); f['券資比']=('lvl',q['ShortSale']/q['MarginPurchase'])
    pc=pd.concat([pd.read_csv(W+'tf_pcr_1/tf_pcr_old.csv',index_col=False),pd.read_csv(W+'tf_pcr_2/tf_pcr_old.csv',index_col=False),pd.read_csv(R+'data/research/pcr.csv',index_col=False)]); pc.columns=[c.strip() for c in pc.columns]; pc['d']=pc['日期'].str.replace('/','-'); pc=pc.drop_duplicates('d').set_index('d').sort_index()
    f['PCR量']=('lvl',pc['買賣權成交量比率%'].astype(float)); f['PCR未平倉']=('lvl',pc['買賣權未平倉量比率%'].astype(float))
    i=pd.read_csv(R+'data/hist/inst_fm.csv'); i['net']=i.long_open_interest_balance_volume-i.short_open_interest_balance_volume; mu={'TX':1,'MTX':.25,'TMF':.05}
    i['netx']=i.net*i.futures_id.map(mu); 
    for w,n in(('外資','外資期貨'),('投信','投信期貨'),('自營商','自營期貨')): f[n]=('chg',i[(i.institutional_investors==w)&i.futures_id.isin(['TX','MTX'])].groupby('date').netx.sum())
    mt=pd.read_csv(W+'fm_mtxd/fm_mtx_daily.csv',usecols=['date','contract_date','open_interest','trading_session']); oi=mt[(mt.trading_session=='position')&(~mt.contract_date.astype(str).str.contains('/'))].groupby('date').open_interest.sum()
    im=i[i.futures_id=='MTX'].groupby('date').net.sum(); f['散戶小台多空比']=('lvl',(-im/oi).dropna())
    o=pd.read_csv(R+'data/research/opt_inst.csv'); o['net']=o.long_open_interest_balance_amount-o.short_open_interest_balance_amount; g=o.pivot_table(index='date',columns=['institutional_investors','call_put'],values='net',aggfunc='sum')
    for w,n in(('外資','外資選'),('自營商','自營選')):
        f[n+'買權']=('chg',g[(w,'買權')]); f[n+'賣權']=('chg',g[(w,'賣權')]); f[n+'淨']=('chg',g[(w,'買權')]-g[(w,'賣權')])
    fr=pd.read_csv(R+'data/foreign.csv').set_index('date').net; f['外資期貨規則用']=('chg',fr)
    tx=pd.read_pickle('tx.pkl'); tw=yh('yahoo_tw/y_twii.csv').close; tx['d']=tx.index.strftime('%Y-%m-%d')
    f['期現價差']=('lvl',pd.Series((tx.c/tw.reindex(tx.index)-1).values,index=tx.d).dropna()); f['台指量']=('lvl%',pd.Series(tx.v.values,index=tx.d))
    f['台指']=('px',pd.Series(np.cumprod(1+tx.r.fillna(0)).values,index=tx.d))
    return {k:(a,pd.Series(v.values,index=pd.to_datetime(v.index)).sort_index()) for k,(a,v) in f.items()}
def us_feats():
    f={}; g=lambda n:yh(f'yahoo_us/{n}.csv').close
    for k,n in dict(標普='y_us_spx',那斯達克='y_us_ixic',費半='y_us_sox',日經='y_as_n225',韓股='y_as_ks11',恆生='y_as_hsi',上證='y_as_sse',美元='y_fx_dxy',銅='y_cm_copper').items(): f[k]=('px',g(n))
    a=yh('yahoo_us/y_us_hyg.csv',True).close/yh('yahoo_us/y_us_lqd.csv',True).close; f['信用HYG/LQD']=('px',a.dropna()); f['EWT']=('px',yh('yahoo_us/y_us_ewt.csv',True).close); f['黃金']=('px',yh('yahoo_us/y_us_gld.csv').close); f['EWT/SPY']=('px',(yh('yahoo_us/y_us_ewt.csv',True).close/yh('yahoo_us/y_us_spy.csv',True).close).dropna())
    f['VIX']=('lvl',g('y_us_vix')); f['VIX期限']=('lvl',(g('y_us_vix')/g('y_us_vix3m')).dropna()); f['MOVE']=('lvl',g('y_us_move')); f['美10年']=('chg',g('y_us_tnx')); f['曲線10-3m']=('chg',(g('y_us_tnx')-g('y_us_irx')))
    ut=pd.read_csv(REPO+'data/research/usdtwd_1d.csv'); f['台幣']=('px',pd.Series(ut.close.values,index=pd.to_datetime(ut.date)))
    return f
if __name__=='__main__':
    T=tw_feats(); U=us_feats(); pickle_=pd.to_pickle((T,U),'feats.pkl')
    for k,(a,v) in {**T,**U}.items(): v=v.dropna(); print(k,a,len(v),v.index[0].date(),v.index[-1].date(),v.iloc[-1])
