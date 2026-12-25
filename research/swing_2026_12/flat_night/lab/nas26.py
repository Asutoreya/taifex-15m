"""那斯達克 100 一分K 2016/1～2026/11：美股跳空＋30 分確認（在 2005～2020 找到的）放到沒看過的 2020/6～2026/11。"""
from us_grid import *; from us_gap import gapsim,go
d=pd.read_pickle('/home/claude/work/fxp/nas_m1.pkl'); q=d.between_time('09:30','15:59'); q=q[q.index.dayofweek<5]; k=(q.index.hour*60+q.index.minute-570).values; day=q.index.normalize(); ud,di=np.unique(day,return_inverse=True); K=390
P=np.full((len(ud),K),np.nan); H=P.copy(); L=P.copy(); P[di,k]=q.close.values; H[di,k]=q.high.values; L[di,k]=q.low.values; Op=np.full(len(ud),np.nan); f=pd.Series(q.open.values).groupby(di).first(); Op[f.index]=f.values
ok=(~np.isnan(P)).sum(1)>200; P,H,L,Op,ud=P[ok],H[ok],L[ok],Op[ok],pd.DatetimeIndex(ud[ok]); P=pd.DataFrame(P).T.ffill(limit=10).T.values; c=np.array([p[~np.isnan(p)][-1] for p in P]); h=np.nanmax(H,1); l=np.nanmin(L,1); pc=np.r_[np.nan,c[:-1]]; tr=np.maximum(h,pc)-np.minimum(l,pc); atr=pd.Series(tr).rolling(20).mean().shift(1).values; ma=pd.Series(c).rolling(60).mean(); own=(pd.Series(c)>ma).shift(1).values.astype(float)
s_=load_state(); tu=on(ud,up.astype(float)).values; fl=(on(ud,s_.flat.astype(float)).fillna(0).values==1); et=(on(ud,s_.etf.astype(float)).fillna(0).values==1); fu=(on(ud,s_.fut.astype(float)).fillna(0).values==1)
good=np.isfinite(Op)&np.isfinite(pc)&np.isfinite(atr)
np.savez('nas26.npz',P=P,Op=Op,pc=pc,atr=atr,c=c,tu=tu,fl=fl,et=et,fu=fu,own=own,good=good); pd.Series(ud).to_pickle('nas26_d.pkl')
def tt(v): v=v[~np.isnan(v)]; return '%+.3f n%3d 勝%2.0f%% t%5.2f'%(v.mean(),len(v),(v>0).mean()*100,v.mean()/v.std()*len(v)**.5) if len(v)>5 else 'n%d'%len(v)
if __name__=='__main__':
    y=np.asarray(ud); a=y<np.datetime64('2020-05-14'); b=~a
    for mode in('gap10','離昨收','first'):
        for m0 in(15,30,45,60,75):
            for th in(.1,.2,.3):
                if mode=='first': x=(P[:,m0-1]-Op)/atr; s=np.where(good&(np.abs(x)>th),np.sign(x),0)
                else: s=gapsim(P,Op,pc,atr,good,m0,th,mode,.75,0,0)
                r=go(P,atr,s.astype(float),m0,.75,387,.00015); x=np.where(s!=0,r/(atr/P[:,m0-1]),np.nan)
                print(mode,m0,th,'季線下 20/5前',tt(x[(tu==0)&a]),'｜20/6後',tt(x[(tu==0)&b]),'｜季線上 20/6後',tt(x[(tu==1)&b]),'‖完全空手 全',tt(x[fl]),'20/6後',tt(x[fl&b]),'‖抱0050',tt(x[et]),'有台指',tt(x[fu]))
