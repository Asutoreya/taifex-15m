"""逐年往前挑（walk-forward）：每年年初只用「以前」的資料，從 1,092 種 × 16 組停損停利裡挑，再拿去做當年。"""
from fast import *
import warnings; warnings.filterwarnings('ignore')
names,off,I,S_,D_,X,E,F_=load(); e1=np.ones(ND,np.int64); yr=YR; first=lambda y:int(np.flatnonzero(yr==y)[0]); last=lambda y:int(np.flatnonzero(yr==y)[-1])
def seq(m,k,d0,d1):
    busy=-1; out=[]
    for j in range(off[m],off[m+1]):
        if D_[j]<d0 or D_[j]>d1 or I[j]<=busy: continue
        q=1 if S_[j]>0 else 0; busy=E[j,k,q]; out.append((D_[j],X[j,k,q],F_[j]))
    return np.array(out,float).reshape(-1,3)
t=lambda v:v.mean()/v.std(ddof=1)*len(v)**.5 if len(v)>5 else np.nan
res={}
for y in range(2015,2027):
    T=tstats(off,I,S_,D_,X,E,F_,e1,NC,0,last(y-1)); a=np.where(T[:,:,0]>=150,T[:,:,2],np.nan); med=np.nanmedian(a,1); med=np.where(np.isfinite(med),med,-9); f=np.where(T[:,:,4]>=80,T[:,:,6],np.nan); fm=np.nanmedian(f,1); fm=np.where(np.isfinite(fm),fm,-9)
    for lab,score in (('全部·16組中位數',med),('空手·16組中位數',fm)):
        if lab[0]=='空' and y<2018: continue
        o=np.argsort(-score); 
        # 前 1／5／20 名（同一家族最多 3 種，免得都是同一件事）
        pick=[]; cnt={}
        for m in o:
            fa=names[m][0]; 
            if cnt.get(fa,0)>=3: continue
            pick.append(m); cnt[fa]=cnt.get(fa,0)+1
            if len(pick)==20: break
        for tag,ks in (('前1',pick[:1]),('前5',pick[:5]),('前20',pick)):
            r=[]
            for m in ks: k=int(np.nanargmax(np.nan_to_num(a[m] if lab[0]=='全' else f[m],nan=-9))); r.append(seq(m,k,first(y),last(y)))
            res.setdefault((lab,tag),[]).append((y,np.concatenate(r)))
        if lab[0]=='全' or y>=2018: print(y,lab,'｜',' ／ '.join('%s(%.1f)'%(names[m][1],score[m]) for m in pick[:4]))
print('\n挑到的方法，隔年（沒看過的資料）表現；單位 ATR、已扣成本')
for k,v in res.items():
    al=np.concatenate([q for _,q in v]); x=al[:,1]; f=al[:,2]==1; print('%-14s %-4s 全部 %5d 筆 勝%4.1f%% %+.3f t%4.1f ｜空手日 %5d 筆 勝%4.1f%% %+.3f t%4.1f ｜逐年(全部)'%(k[0],k[1],len(x),100*(x>0).mean(),x.mean(),t(x),f.sum(),100*(x[f]>0).mean(),x[f].mean(),t(x[f])),' '.join('%d:%+.2f'%(y%100,q[:,1].mean()) for y,q in v if len(q)))
