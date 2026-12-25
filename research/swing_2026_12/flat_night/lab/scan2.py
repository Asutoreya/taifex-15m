"""第二輪：用籌碼、選擇權、美股隔夜、匯率、波動…共 40 種特徵決定台指多空（開盤進、開盤出）。"""
from masks import *; import numba as nb, pickle, time
T,U=pd.read_pickle('feats.pkl'); tx=pd.read_pickle('tx.pkl'); s=load_state(); tw,up=tw_ma(60)
DX=tx.index; o2o=((1+tx.day)*(1+tx.on.shift(-1))-1).fillna(0).values; vol=pd.Series(tx.r.fillna(0).values).ewm(span=40,min_periods=30).std().shift(1).values; lev=np.nan_to_num(np.minimum(3.,.15/252**.5/np.maximum(vol,1e-5)))
real=np.asarray(DX>='2015-06-15'); old=np.asarray((DX>='1998-09-01')&(DX<'2015-06-15')); uu=on(DX,up.astype(float)).fillna(1).values
F=lambda c:(on(DX,s[c].astype(float)).fillna(0).values==1)&real
MK=dict(空手=F('flat'),抱0050=F('etf'),沒台指=F('nofut'),舊季線下=(uu==0)&old,舊季線上=(uu==1)&old,全部=np.asarray(DX>='1998-09-01'))
COST=2e-4
@nb.njit(cache=True)
def pos(z,th,sg,h):
    p=np.zeros(len(z)); k=0
    for i in range(len(z)):
        if sg*z[i]>=th: k=h
        if k>0: p[i]=1.; k-=1
    return p
@nb.njit(cache=True)
def pnl(p,d,r,lev,m,cost):
    """只在 m 的日子有部位。回傳 平均、標準差、天數、有部位天數；損益序列。"""
    y=np.zeros(len(p)); q0=0.
    for i in range(len(p)):
        q=p[i]*d*lev[i] if m[i] else 0.
        y[i]=q*r[i]-abs(q-q0)*cost; q0=q
    return y
def roll(x,n): s_=pd.Series(x); return s_.rolling(n,min_periods=int(n*.6)).mean().values,s_.rolling(n,min_periods=int(n*.6)).std().values
def zs(kind,v):
    x=v.dropna().values.astype(float); out={}
    for k in(1,3,5,10,20):
        if kind=='flow': y=pd.Series(x).rolling(k).sum().values
        elif kind in('px','lvl%'): y=np.full(len(x),np.nan); y[k:]=np.log(np.maximum(x[k:],1e-9)/np.maximum(x[:-k],1e-9))
        else: y=np.full(len(x),np.nan); y[k:]=x[k:]-x[:-k]
        for w in(60,250):
            m,sd=roll(y,w); m=np.r_[np.nan,m[:-1]]; sd=np.r_[np.nan,sd[:-1]]          # 用前 w 天（不含當天）
            out[f'{k}日變化/{w}']=(y-(m if kind=='flow' else 0))/sd
    if kind in('lvl','lvl%','px'):
        for w in(20,60,250): m,sd=roll(x,w); out[f'水準/{w}']=(x-m)/sd
    return {a:np.nan_to_num(b,nan=0.,posinf=0,neginf=0) for a,b in out.items()}
if __name__=='__main__':
    t0=time.time(); rows=[]; PA=[]; PB=[]
    for nm,(kind,v) in {**T,**U}.items():
        v=v.dropna(); i=v.index.searchsorted(DX)-1; ok=(i>=0)&((DX-v.index[np.maximum(i,0)]).days<=12); first=v.index[0]+pd.Timedelta(days=120)
        for zn,z in zs(kind,v).items():
            zz=np.where(ok,z[np.maximum(i,0)],0.)
            for th in(1.,1.5,2.):
                for sg in(1,-1):
                    for h in(1,2,3,5,10):
                        p=pos(zz,th,sg,h)
                        for d in(1.,-1.):
                            r=[]
                            for mk,m in MK.items():
                                y=pnl(p,d,o2o,lev,m,COST); q=y[m&np.asarray(DX>=first)]; sd=q.std() if len(q) else 0; r+=[q.mean()/sd*252**.5 if sd>1e-9 and len(q)>200 else np.nan]
                                if mk=='空手': PA.append(y[m].astype(np.float32)); use=float((p[m]!=0).mean())
                                if mk=='沒台指': PB.append(y[m].astype(np.float32))
                            rows.append((nm,zn,th,sg,h,d,use,*r))
    d=pd.DataFrame(rows,columns=['特徵','算法','門檻','邊','抱','方向','用']+list(MK)); pickle.dump((d,np.array(PA),np.array(PB)),open('scan2.pkl','wb')); print(len(d),'組',round(time.time()-t0),'秒')
    pd.set_option('display.width',250); pd.set_option('display.unicode.east_asian_width',True); pd.set_option('display.max_rows',400)
    u=d[d.用>.05]; print('空手 Sharpe 分位 1/5/25/50/75/95/99',np.nanpercentile(u.空手,[1,5,25,50,75,95,99]).round(2)); print(u[list(MK)].corr('spearman').round(2).to_string())
    u=u.assign(邊=np.where(u.邊>0,'高','低'),方=np.where(u.方向>0,'多','空')); g=u.groupby(['特徵','邊','方'])[list(MK)].median(); g['組']=u.groupby(['特徵','邊','方']).size(); print(g.sort_values('空手',ascending=False).head(45).round(2).to_string())
