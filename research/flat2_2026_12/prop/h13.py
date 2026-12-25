"""H13 用微台（真正下單的商品）自己的 1 分K 重算早盤修正單（2024/7/29～2026/12/24）：08:45 開盤價、10:00 收盤價、停損；和用大台算的差多少；分『市價晚 1 分鐘』。"""
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/prop')
from h1 import *
K='/home/user/xswcde12345-byte/tw-kline-data/data/shioaji/'
def rd(s): x=pd.read_csv(f'{K}{s}/{s}_1m.csv.gz'); x['d']=x.datetime.str[:10]; x['t']=x.datetime.str[11:16]; return x[(x.t>='08:46')&(x.t<='13:45')]
T,X=rd('TMFR1'),rd('TXFR1'); L=(nC[:,-1]-nC[a,u+89])/PA; ap=PA/PC
def mat(x):
    M={k:np.full((ND,300),np.nan) for k in ('open','high','low','close','volume')}; j=x.t.str[:2].astype(int)*60+x.t.str[3:].astype(int)-526; r=x.d.map(DIX); q=r.notna()&(j>=0)&(j<300)
    for k in M: M[k][r[q].astype(int),j[q]]=x[k][q]
    c=pd.DataFrame(M['close']).ffill(axis=1).values; p=np.c_[np.full(ND,np.nan),c[:,:-1]]
    for k in ('open','high','low'): m=np.isnan(M[k]); M[k][m]=p[m]
    M['close']=c; return M
MT,MX=mat(T),mat(X); S0=np.array([d>='2024-07-29' for d in DATES])
for th in (.3,.4,.5):
    for ent in (0,1,3):
        r=np.flatnonzero(ok&S0&(abs(L)>th)&np.isfinite(MT['open'][:,ent])&np.isfinite(MX['open'][:,ent])); s=-np.sign(L[r]).astype(np.int64); o_=[]
        for M in (MT,MX):
            p0=M['open'][r,ent]; w_=walk(M['open'],M['high'],M['low'],M['close'],r,np.full(len(r),ent),np.full(len(r),74),s,.75*ap[r]*p0,np.zeros(len(r))); o_.append(w_[:,0]/p0/ap[r]-COST/ap[r])
        d=o_[0]-o_[1]; print(f'>{th} 晚 {ent} 分：微台',f(o_[0]),'｜大台同資料源',f(o_[1]),'｜差 平均 %+.4f、絕對值中位 %.4f、最大 %.3f ATR'%(d.mean(),np.median(abs(d)),abs(d).max()),'｜我的矩陣',f(fade(L,th,74,sl=.75,ent=ent)[r]))
r=np.flatnonzero(ok&S0&(abs(L)>.4)); e=(MT['open'][r,0]/MX['open'][r,0]-1)*1e4; print('訊號日 微台−大台 開盤價 bp：平均 %.2f 絕對值中位 %.2f 95%% %.1f 最大 %.1f；08:45 那分鐘微台成交量 中位 %d 最少 %d'%(np.nanmean(e),np.nanmedian(abs(e)),np.nanpercentile(abs(e),95),np.nanmax(abs(e)),np.nanmedian(MT['volume'][r,0]),np.nanmin(MT['volume'][r,0])))
print('08:45 第一分鐘的高低差（ATR）中位 %.3f；5 分鐘內對自己最不利 %.3f'%(np.nanmedian((MX['high'][r,0]-MX['low'][r,0])/MX['open'][r,0]/ap[r]),np.nanmedian(np.where(-np.sign(L[r])>0,MX['open'][r,0]-np.nanmin(MX['low'][r,:5],1),np.nanmax(MX['high'][r,:5],1)-MX['open'][r,0])/MX['open'][r,0]/ap[r])))
