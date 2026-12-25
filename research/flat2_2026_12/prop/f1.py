"""F1 0050 開關：單一 60 日線 vs 多條均線集成（權重＝站上的比例）；加權指數 1997 起、日經、韓國、香港、上海、標普當樣本外。
每日報酬扣 0.1%×換手（0050 稅費約 0.07～0.1%＋價差；小型 0050 期更低）。再看『規則沒台指單的日子』實際改變了什麼。"""
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/prop')
from lib import *
WD=S+'world/'; W=S+'world/'
import glob
def rd(p):
    x=pd.read_csv(p); x.columns=[c.lower() for c in x.columns]; dc=[c for c in x.columns if 'date' in c][0]; x[dc]=pd.to_datetime(x[dc]); s=x.drop_duplicates(dc).set_index(dc); return pd.to_numeric(s['close'],errors='coerce').dropna()
IDX={'加權':W+'yahoo_tw/y_twii.csv'}
for k,g in (('日經','n225'),('韓國','ks11'),('香港','hsi'),('上海','sse'),('標普','spx'),('那斯達克','ixic')):
    f=[p for p in glob.glob(W+'*/*.csv') if os.path.basename(p).lower().replace('y_us_','').replace('y_tw_','').replace('y_as_','').replace('y_','').replace('.csv','')==g]; 
    if f: IDX[k]=f[0]
print(IDX)
NS=(20,40,60,80,100,120,150,200)
def st(r): r=r.dropna(); e=(1+r).cumprod(); return '夏普%+.2f 年化%+.1f%% 回檔%.0f%%'%(r.mean()/r.std()*252**.5,(e.iloc[-1]**(252/len(r))-1)*100,((e/e.cummax()).min()-1)*100)
def sigs(c):
    d={f'{n}日線':(c>c.rolling(n).mean()).astype(float).where(c.rolling(n).mean().notna()) for n in NS}; D=pd.DataFrame(d); D['集成8條']=D[[f'{n}日線' for n in NS]].mean(axis=1); D['集成40/60/100']=D[['40日線','60日線','100日線']].mean(axis=1); D['集成8條>半數']=(D['集成8條']>.5).astype(float)
    mo=pd.DataFrame({n:(c>c.shift(n)).astype(float) for n in (20,60,120,250)}).mean(axis=1); D['動能20/60/120/250']=mo; D['抱著']=1.; return D.dropna()
if __name__=='__main__':
    for k,p in IDX.items():
        c=rd(p); c=c[c.index>='1996-06-01']; r=c.pct_change(); r=r.where(r.abs()<.2); D=sigs(c); vol=r.ewm(span=30).std().shift(1)*252**.5
        print('==',k,c.index[0].date(),c.index[-1].date()); 
        for nm in ['抱著','40日線','60日線','100日線','200日線','集成40/60/100','集成8條','集成8條>半數','動能20/60/120/250']:
            w=D[nm].shift(1); y=(w*r-w.diff().abs().fillna(0)*.001).reindex(D.index); print('  ',nm.ljust(16),st(y),'｜2011 前',st(y[y.index<'2011']),'｜2011 起',st(y[y.index>='2011']),'換手%.0f'%(w.diff().abs().sum()/len(w)*252))
    # 台灣帳戶：只在沒台指單的日子
    c=rd(IDX['加權']); r=c.pct_change(); D=sigs(c); at=pd.Series(PA/PC,index=pd.to_datetime(DATES)); npz=pd.Series(NOPOS,index=pd.to_datetime(DATES)); fl=pd.Series(FLAT,index=pd.to_datetime(DATES)); ix=r.index[r.index.isin(npz.index[npz.values])&(r.index>='2015-06-15')]; tw=(0.01/at).clip(upper=1).reindex(ix)
    print('== 規則沒有台指單的日子（2015/6～），權重 min(1,1%/ATR%)×訊號，加權指數日報酬'); 
    for nm in ['抱著']+[f'{n}日線' for n in NS]+['集成40/60/100','集成8條','集成8條>半數','動能20/60/120/250']:
        w=D[nm].shift(1).reindex(ix)*tw; y=w*r.reindex(ix)-(D[nm].shift(1).diff().abs().reindex(ix)*tw)*.001; m=ix<'2020-12-31'; f=fl.reindex(ix).values; g=lambda z:'%+.2f/%+.1f%%'%(z.mean()/z.std()*252**.5,z.sum()*100); print('  ',nm.ljust(16),'全部 夏普/合計',g(y),'前半',g(y[m]),'後半',g(y[~m]),'｜現在空手的那些天',g(y[f]) if y[f].std()>0 else '0','現在抱0050的那些天',g(y[~f]))
