"""D4 橫斷面反轉照「空手段」實際做：段落第一天收盤排好、抱到段落結束；含完整進出成本。拆多方腳、空方腳。另用『季線下段落』2012 起當較大樣本。"""
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/prop')
from d3 import *
tx=pd.Series(prod('TX').RC,index=DATES).reindex(ix).fillna(0)
def spells(m):
    m=np.asarray(m,bool); a=np.flatnonzero(m&~np.r_[False,m[:-1]]); b=np.flatnonzero(m&~np.r_[m[1:],False]); return list(zip(a,b))
def run(sp,n,k,minv=500,maxh=20,mind=1):
    out=[]; sc=np.log1p(R.fillna(0)).rolling(n).sum(); av=V.rolling(20,min_periods=10).mean()
    for a,b in sp:
        if b-a<mind: continue
        i=a
        while i<b:
            j=min(i+maxh,b); s=sc.iloc[i].where((av.iloc[i]>=minv)&R.iloc[i].notna()).dropna()
            if len(s)>=max(3*k,10):
                o=s.sort_values(); lo,hi=o.index[:k],o.index[-k:]; rl=(1+R.iloc[i+1:j+1][lo].fillna(0)).prod()-1; rh=(1+R.iloc[i+1:j+1][hi].fillna(0)).prod()-1; c=spr.iloc[i][lo].fillna(.004).mean(),spr.iloc[i][hi].fillna(.004).mean(); t=(1+tx.iloc[i+1:j+1]).prod()-1
                out.append((ix[i],j-i,rl.mean()-c[0],-(rh.mean())-c[1],rl.mean()-t-c[0]-.0003,t))
            i=j
    return pd.DataFrame(out,columns=['d','h','L','S','LH','tx'])
if __name__=='__main__':
    for lab,m in (('空手段 2015/6～2023/3',FL_.values&(ix>='2015-06-15')),('季線下段 2012～2023/3',~UP_.values&(ix>='2012'))):
        sp=spells(m); print(lab,len(sp),'段')
        for n in (10,20,40):
            for k in (3,5,10):
                d=run(sp,n,k); y=d.L+d.S; f=lambda x:'%+.2f%%/段 t%.1f'%(x.mean()*100,tstat(x.values)); dd=pd.to_datetime(d.d); print(f'  {n}日排名 各{k}檔 {len(d)}次 平均抱{d.h.mean():.0f}天','多空合計',f(y),'多方腳扣台指',f(d.LH),'空方腳加台指',f(d.S+d.tx),'每年約 %+.1f%%'%(y.sum()/((len(ix[ix>=d.d.min()]))/245)*100),'前半',f(y[dd<'2018-08']),'後半',f(y[dd>='2018-08']),'拿掉最好3次 %+.2f%%'%(np.sort(y)[:-3].mean()*100))
