"""大跌後加碼：事件研究＋策略。只用當天收盤以前的資料，決定後隔一天才生效（保守）。"""
import csv, numpy as np, bisect, itertools, json
W='/home/claude/work/w/'
def yh(f,col='close'):
    out={}
    for r in csv.DictReader(open(W+f)):
        try: v=float(r[col])
        except: continue
        if v>0: out[r['date']]=v
    return out
MK={'台股加權':yh('yahoo_tw/y_twii.csv'),'標普500':yh('yahoo_us/y_us_spx.csv'),'那斯達克':yh('yahoo_us/y_us_ixic.csv'),'日經':yh('yahoo_us/y_as_n225.csv'),'韓股':yh('yahoo_us/y_as_ks11.csv'),'恆生':yh('yahoo_us/y_as_hsi.csv')}
TRI={r['date']:float(r['price']) for r in csv.DictReader(open(W+'tri/fm_tri_TAIEX.csv'))}
VIX={}
for r in csv.DictReader(open(W+'cboe/cboe_VIX.csv')):
    m,d,y=r['DATE'].split('/'); VIX[f'{y}-{m}-{d}']=float(r['CLOSE'])
VD=sorted(VIX); VV=np.array([VIX[d] for d in VD])
MG={}
for r in csv.DictReader(open(W+'fm_margin/fm_margin.csv')):
    if r['name']=='MarginPurchaseMoney' or r['name']=='MarginPurchase':
        MG.setdefault(r['name'],{})[r['date']]=float(r['TodayBalance'])
MG=MG.get('MarginPurchaseMoney') or MG['MarginPurchase']
def series(m):
    ds=sorted(m); return ds,np.array([m[d] for d in ds])
def vix_at(d,k=0):
    i=bisect.bisect_left(VD,d)-1-k   # 前一個美股收盤
    return VV[i] if i>=0 else np.nan
def signals(ds,C,D=.2,entry='ma20',stop=.08,maxd=250,exit_='peak'):
    """回傳每天的狀態（1＝加碼中）與事件清單。"""
    n=len(C); hi=np.array([C[max(0,i-251):i+1].max() for i in range(n)])
    cs=np.cumsum(np.r_[0,C]); ma=lambda k,i:(cs[i+1]-cs[i+1-k])/k if i>=k-1 else np.nan
    if entry=='vix': vx=np.array([vix_at(d) for d in ds]); vpk=np.array([np.nanmax(vx[max(0,i-59):i+1]) for i in range(n)])
    if entry=='margin':
        md,mv=series(MG); mg=np.array([mv[bisect.bisect_right(md,d)-1] if bisect.bisect_right(md,d) else np.nan for d in ds]); mpk=np.array([np.nanmax(mg[max(0,i-59):i+1]) for i in range(n)])
    st=np.zeros(n); armed=False; low=np.inf; peak=0; inpos=False; t0=0; ev=[]; cur=None
    for i in range(252,n):
        dd=C[i]/hi[i]-1
        if inpos:
            st[i]=1
            done=(exit_=='peak' and C[i]>=peak) or i-t0>=maxd
            stopd=C[i]<low*(1-stop)
            if done or stopd:
                inpos=False; cur['exit']=ds[i]; cur['why']='停損' if stopd and not done else ('回前高' if C[i]>=peak else '到期'); cur['ret']=C[i]/cur['px']-1
                if stopd and not done: armed=True; low=C[i]
                else: armed=False
            continue
        if not armed and dd<=-D: armed=True; low=C[i]; peak=hi[i]
        if armed:
            low=min(low,C[i])
            if   entry=='now': go=True
            elif entry=='ma20': go=C[i]>ma(20,i)
            elif entry=='ma50': go=C[i]>ma(50,i)
            elif entry=='bounce10': go=C[i]>=low*1.10
            elif entry=='vix': go=vpk[i]>=30 and vx[i]<=.7*vpk[i]
            elif entry=='margin': go=(mg[i]/mpk[i]-1<=-.2) and C[i]>ma(20,i) if not np.isnan(mg[i]) else False
            if go:
                inpos=True; t0=i; cur={'entry':ds[i],'px':C[i],'low':low,'dd':C[i]/peak-1,'peak':peak}; ev.append(cur)
                f=lambda k:C[min(n-1,i+k)]/C[i]-1 if i+k<n else np.nan
                cur.update(r60=f(60),r120=f(120),r250=f(250),mae=C[i:min(n,i+251)].min()/C[i]-1)
            elif C[i]>=peak: armed=False
    return st,ev
def strat(ds,C,st,L=2.,fin=.02,base=1.,cost=.001):
    r=np.r_[0,C[1:]/C[:-1]-1]; e=np.where(st>0,L,base); e=np.r_[base,base,e[:-2]]   # 收盤決定，隔一天才生效
    pr=e*r-np.maximum(e-1,0)*fin/252-np.abs(np.diff(np.r_[base,e]))*cost
    return pr,e
def met(r):
    v=np.cumprod(1+r); y=len(r)/252; return dict(cagr=(v[-1]**(1/y)-1)*100,dd=(v/np.maximum.accumulate(v)-1).min()*100,sh=r.mean()/r.std()*252**.5)
