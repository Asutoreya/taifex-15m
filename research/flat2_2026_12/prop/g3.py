"""G3 美國散戶大賣 → 空手時買（台指、那斯達克、標普、費半）：把 z 整條錯開（每次平移 k 週）重做整個搜尋；逐筆列出；不重疊的進場。"""
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/prop')
import io,contextlib
with contextlib.redirect_stdout(io.StringIO()): from g2 import *
TG=('加權','那斯達克','標普','費半'); SR={'NQ':Z.NQ,'NQ合併':nqc,'ES':Z.ES,'道瓊':Z['道瓊'],'羅素':Z['羅素'],'平均':c4*1.35}      # 平均的標準差較小，放大到同一尺度
print('z 標準差',{k:round(float(v.std()),2) for k,v in SR.items()})
W_=pd.DatetimeIndex(sorted(set().union(*[set(v.dropna().index) for v in SR.values()]))); W_=W_[W_>='2010-12-01']
def fw(px,h,ix,cond):
    r=np.full(len(ix),np.nan); c=np.zeros(len(ix),bool); p=px.index
    for i,t in enumerate(ix):
        j=p.searchsorted(t+pd.Timedelta(days=3),side='right')
        if j+h<len(p): r[i]=(px.iloc[j+h]/px.iloc[j]-1)*100; c[i]=cond(p[j])
    return r,c
for lab,a,b,cf in (('空手 2015/6～','2015-06-01','2027-01-01',lambda tgt:(lambda d:bool(fl.get(d,False)))),('自己季線下 2006/12～2015/6','2006-12-01','2015-06-15',lambda tgt:below(PX[tgt])),('自己季線下 2015/6～','2015-06-15','2027-01-01',lambda tgt:below(PX[tgt]))):
    ix=pd.DatetimeIndex([t for t in (Z.index if '2006' in a else W_) if pd.Timestamp(a)<=t<pd.Timestamp(b)]); Fm={(t,h):fw(PX[t],h,ix,cf(t)) for t in TG for h in (5,10,20)}; Sg={k:v.reindex(ix).values for k,v in SR.items() if v.reindex(ix).notna().sum()>50}; CO=[(k,th,t,h) for k in Sg for th in (-1.,-1.25,-1.5,-1.75) for t in TG for h in (5,10,20)]
    def run(shift):
        out=[]
        for k,th,t,h in CO:
            z=np.roll(Sg[k],shift); r,c=Fm[(t,h)]; q=c&np.isfinite(r); x=r[q&(z<=th)]; m=r[q].mean(); s=r[q].std(); out.append((x.mean()-m)/(s/len(x)**.5) if len(x)>=6 else np.nan)
        return np.array(out)
    o=run(0); N=[run(k) for k in range(6,len(ix)-6)]; mx=np.array([np.nanmax(n) for n in N]); md=np.array([np.nanmedian(n) for n in N]); i=np.nanargmax(o)
    print(f'{lab}：{np.isfinite(o).sum()}/{len(CO)} 組，中位 t {np.nanmedian(o):.2f}，正的 {np.nanmean(o>0)*100:.0f}%，最好 {CO[i]} t{o[i]:.2f}；平移校正 p 最好 {(mx>=np.nanmax(o)).mean():.3f} 中位 {(md>=np.nanmedian(o)).mean():.3f}（{len(N)} 次平移）'); D_=pd.DataFrame(CO,columns=['k','th','t','h']); D_['s']=o; print(D_.groupby('k').s.median().round(2).to_dict(),D_.groupby('t').s.median().round(2).to_dict(),D_.groupby('h').s.median().round(2).to_dict())
print('空手時 NQ合併 z≤−1.5 逐筆（10 日、20 日後）')
for t,v in nqc.dropna().items():
    j=PX['加權'].index.searchsorted(t+pd.Timedelta(days=3),side='right'); 
    if v<=-1.5 and j+20<len(PX['加權']) and bool(fl.get(PX['加權'].index[j],False)): 
        d=PX['加權'].index[j]; o=[]
        for tg in ('加權','那斯達克'):
            p=PX[tg]; jj=p.index.searchsorted(d); o+= [f'{tg} '+' '.join(f'{h}日{(p.iloc[jj+h]/p.iloc[jj]-1)*100:+.1f}' for h in (5,10,20) if jj+h<len(p))]
        print('  ',d.date(),'z %.2f'%v,' ｜ '.join(o))
