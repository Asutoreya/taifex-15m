"""避險組合：三腳（金、美元、美債）vs 兩腳（金、美債，不碰外匯）vs 只有金。每天做／只在完全空手做。假世界 60 個＋真實規則。"""
from ovfake import *
AL,COST=pickle.load(open('align2.pkl','rb')); import ovfake; ovfake.AL,ovfake.COST=AL,COST
F3=pickle.load(open('fakes3.pkl','rb')); D=pd.to_datetime(F_[0][0]); base=pd.read_pickle('base_acct.pkl')
import combo; from combo import trio as _t, S as SR, ST, on as ON
def first35(r,h=1260,step=21):
    v=np.cumprod(1+r); c=t=0
    for i in range(0,len(r)-h,step): w=np.r_[1.,v[i:i+h]/(v[i-1] if i else 1.)]; c+=(w/np.maximum.accumulate(w)-1).min()<=-.35; t+=1
    return c/t*100
sets={'三腳':('GLDx','DXY','f_US10x'),'兩腳 金＋美債':('GLDx','f_US10x'),'只有金':('GLDx',)}
def real(ks,tv,st):
    o=[]
    for seg in('old','new'):
        ix_=base[seg].index; y=np.zeros(n); m=(on(IX,ST['flat'].astype(float)).fillna(0).values==1) if st=='flat' else np.ones(n,bool); m=m&np.asarray(IX>='2015-06-15')
        for k in ks: R_,h,W_=AL[k]; w=W_['站上100日線|L']*(tv/.15)/len(ks)**.5; q=np.where(m,w,0.); y+=q*R_-np.abs(np.diff(q,prepend=0.))*COST[k]/1e4
        j_=ix_.searchsorted(IX,side='right'); z=np.zeros(len(ix_)+1); q=(IX>=ix_[0])&(j_<len(ix_)+1); np.add.at(z,np.minimum(j_[q],len(ix_)),y[q]); z=z[:-1]; r=base[seg].values; b,a=SR(r),SR(r+z); o.append('%s %.1f/%.2f/%.1f→%.1f/%.2f/%.1f'%(seg,*b,*a))
    return '｜'.join(o)
for nm,ks in sets.items():
    for tv in(.10,.15):
        L=make([(k,'站上100日線|L',1) for k in ks],tv)
        for st in('flat','每天'):
            X=[];O=[]
            for i in range(50):
                x=F_[i]; m=(np.isin(x[3][sd],(0,)) if st=='flat' else np.ones(n,bool))&(IX>=ds[0]); a=pnl(L,m); r=F3[i][5].astype(float); X.append([*np.array(S(r+a))-np.array(S(r)),first35(r),first35(r+a)]); z=a if st!='flat' else a[x[3]==0]; O.append((z.mean()*25200,z.mean()/(z.std()+1e-12)*252**.5))
            X=np.array(X); O=np.array(O); print('%-10s %2.0f%% %-4s 自己：年%+.1f%% 夏普%.2f｜假世界 年化%+.1f 夏普%+.2f 回檔%+.1f 5年碰-35%% %.0f→%.0f%%｜真實 %s'%(nm,tv*100,st,*np.median(O,0),*np.median(X[:,:3],0),*np.median(X[:,3:],0),real(ks,tv,st)))
for nm,ks in sets.items():
    v=pd.Series(pnl(make([(k,'站上100日線|L',1) for k in ks],.10),(IX>=ds[0])),index=D); print(nm,'每天做 逐段夏普',{f'{a}-{b}':round(float(v[str(a):str(b)].mean()/v[str(a):str(b)].std()*252**.5),2) for a,b in((2000,2004),(2005,2009),(2010,2014),(2015,2019),(2020,2023),(2024,2026))},'全期 %.1f%%/%.2f/%.1f%%'%(v.mean()*25200,v.mean()/v.std()*252**.5,S(v.values)[2]))
