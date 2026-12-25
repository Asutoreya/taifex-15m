"""防禦股籃子：完全空手時買電信三雄／＋統一超＋統一，含交易成本；空手滿幾天才買；舊段用『加權在季線下』當代理。"""
from masks import *
R=pd.read_pickle('twstk.pkl'); s=load_state(); tw,up=tw_ma(60); ix=R.index
fl=(on(ix,s.flat.astype(float)).fillna(0)==1).values&np.asarray(ix>='2015-06-15'); u=on(ix,up.astype(float)).fillna(1).values; old=np.asarray((ix>='2003-01-01')&(ix<'2015-06-15')); od=(u==0)&old
B={'電信三雄':['2412','3045','4904'],'統一雙雄':['1216','2912'],'五檔':['2412','3045','4904','1216','2912'],'中華電':['2412'],'0050':['0050'],'金融4':['2886','2892','5880','2884']}
def run(ks,m,wait=1,cb=.0006,cs=.0036):
    """m 成立滿 wait 天才買（隔天生效由遮罩本身保證）；成本：買 0.06%、賣 0.06%+0.3% 稅"""
    r=R[ks].mean(axis=1).fillna(0).values; q=np.zeros(len(m)); k=0
    for i in range(len(m)):
        k=k+1 if m[i] else 0; q[i]=1. if k>=wait else 0.
    y=q*r; d=np.diff(q,prepend=0.); y[d>0]-=cb; y[np.flatnonzero(d<0)-1]-=cs; return y,q
def st(y,m): z=y[m]; v=np.cumprod(1+z); return '年%6.1f%% 夏普%5.2f 累積%+6.1f%% 回檔%6.1f%%'%(z.mean()*25200,z.mean()/(z.std()+1e-12)*252**.5,(v[-1]-1)*100,(v/np.maximum.accumulate(np.r_[1.,v])[1:]-1).min()*100)
for nm,ks in B.items():
    for w in(1,3,5,10):
        a,qa=run(ks,fl,w); b,qb=run(ks,od,w); a0,_=run(ks,fl,w,0,0); print('%-5s 滿%2d天｜空手 不計成本 %s ｜含成本 %s 進出%d次｜舊代理含成本 %s 進出%d次'%(nm,w,st(a0,fl),st(a,fl),(np.diff(qa,prepend=0)>0).sum(),st(b,od),(np.diff(qb,prepend=0)>0).sum()))
y,q=run(B['五檔'],fl,1); print('五檔 逐年（空手日，含成本）',pd.Series(y[fl],index=ix[fl]).groupby(ix[fl].year).sum().mul(100).round(1).to_dict())
y,q=run(B['電信三雄'],fl,1); print('電信 逐年',pd.Series(y[fl],index=ix[fl]).groupby(ix[fl].year).sum().mul(100).round(1).to_dict())
y,q=run(B['五檔'],od,1); print('五檔 舊',pd.Series(y[od],index=ix[od]).groupby(ix[od].year).sum().mul(100).round(1).to_dict())
