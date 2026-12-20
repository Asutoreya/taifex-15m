"""1) 三個市場（台股、那斯達克、費半）依動能輪動；2) 台指規則空手時，那斯達克規則的鄰近參數；3) 空手時依動能選 0050 或那斯達克。"""
exec(open('nq4.py').read().split("print('2018/8～2026/12/11")[0])
print('=====')
def ser(p):
    d={}
    for r in csv.DictReader(open(W+p)):
        try: d[r['date']]=float(r['close'])
        except: pass
    return d
TW_=ser('yahoo_tw/y_twii.csv'); SX_=ser('yahoo_us/y_us_sox.csv'); NX_=ser('yahoo_us/y_us_ixic.csv')
# 以美股日期為軸，台股用「該美股日期之前（含）最後一個台股收盤」
DA=[d for d in sorted(NX_) if d>='1999-01-01' and d in SX_]
def ff(src,days):
    ks=sorted(src); out=[]
    for d in days:
        j=bisect.bisect_right(ks,d)-1; out.append(src[ks[j]] if j>=0 else np.nan)
    return np.array(out)
PX={'台股':ff(TW_,DA),'那斯達克':ff(NX_,DA),'費半':ff(SX_,DA)}
def mom_rot(look=126,ma=200,tv=0.40,cap=2.0,start='2000-01-03',end='2026-12-11',reb=21,cost=0.0005,only=None):
    names=only or list(PX); n=len(DA)
    lrs={k:np.r_[0,np.diff(np.log(v))] for k,v in PX.items()}
    E=1.0; hold=None; w=0.0; out=[]; s=bisect.bisect_left(DA,start); e=bisect.bisect_right(DA,end)
    for i in range(s,e):
        if hold: E*=1+w*(PX[hold][i]/PX[hold][i-1]-1)
        if (i-s)%reb==0:
            best=None;bm=-9
            for k in names:
                p=PX[k]
                if i<max(look,ma): continue
                if p[i]<np.mean(p[i-ma+1:i+1]): continue
                m=p[i]/p[i-look]-1
                if m>bm: bm,best=m,k
            nw=0.0
            if best:
                sg=lrs[best][i-19:i+1].std()*np.sqrt(252); nw=min(cap,tv/sg) if sg>0 else cap
            if best!=hold or abs(nw-w)>0.2*max(w,1e-9): E*=1-cost*(abs(nw-w) if best==hold else (w+nw)); hold,w=best,nw
        out.append(E)
    e_=np.array(out); r=np.diff(np.log(e_)); yrs=len(e_)/252; dd=e_/np.maximum.accumulate(e_)-1
    return f"年化 {(e_[-1]**(1/yrs)-1)*100:5.1f}%／回檔 {dd.min()*100:6.1f}%／Sharpe {r.mean()/r.std()*np.sqrt(252):.2f}"
print('\n台指規則空手時「一半那斯達克規則、一半 0050」：那斯達克規則的鄰近參數')
rt=np.r_[0,np.diff(eTX0)/eTX0[:-1]]; r50=np.r_[0,np.diff(eTX)/eTX[:-1]]
def S(e):
    e=np.asarray(e); r=np.diff(np.log(e)); yrs=len(e)/252; dd=e/np.maximum.accumulate(e)-1
    return f'年化 {(e[-1]**(1/yrs)-1)*100:5.1f}%／回檔 {dd.min()*100:6.1f}%／Sharpe {r.mean()/r.std()*np.sqrt(252):.2f}'
res=[]
for tv in (0.30,0.40,0.50):
    for mn,mm in ((100,M100),(150,ma(150) if 'ma150' in NQ[0] else None),(200,M200)):
        if mm is None:
            cc=np.array([b['c'] for b in NQ]); mm=np.array([cc[max(0,i-149):i+1].mean() if i>=149 else np.nan for i in range(N)])
        TT=hyst(mm,.01,.02)
        for ku,kd in ((1.0,1.0),(1.25,0.5),(1.5,0.5)):
            Lv=np.minimum(2.0,tv/np.where(np.isnan(sig20),np.inf,sig20))
            kk=np.where(ztf>=1.5,ku,np.where(ztf<=-1.5,kd,1.0))
            Wn=np.minimum(2.0,Lv*TT*kk)
            eu=bt(Wn,'2018-08-09','2026-12-11')['eq']
            en=np.array([eu[max(bisect.bisect_left(DU,d)-1,0)] for d in DT]); rn_=np.r_[0,np.diff(en)/en[:-1]]
            cb=np.cumprod(1+np.where(busy,rt,0.5*rn_+0.5*(r50-rt)))
            e_=cb; r_=np.diff(np.log(e_)); yrs=len(e_)/252
            res.append(((e_[-1]**(1/yrs)-1)*100,(e_/np.maximum.accumulate(e_)-1).min()*100,r_.mean()/r_.std()*np.sqrt(252),(en[-1]**(1/yrs)-1)*100,tv,mn,ku,kd))
R=np.array([x[:4] for x in res])
print(f'  27 組：組合年化 中位 {np.median(R[:,0]):.1f}%（最差 {R[:,0].min():.1f}%、最好 {R[:,0].max():.1f}%），回檔 中位 {np.median(R[:,1]):.1f}%（最差 {R[:,1].min():.1f}%），Sharpe 中位 {np.median(R[:,2]):.2f}（最差 {R[:,2].min():.2f}）；那斯達克規則自己年化 中位 {np.median(R[:,3]):.1f}%')
print(f'  對照：現在（空手抱 0050）{S(eTX)}')
print(f'  比現在年化高的組數 {np.sum(R[:,0]>96.2)}/27、Sharpe 高的 {np.sum(R[:,2]>2.26)}/27、回檔更深的 {np.sum(R[:,1]<-21.25)}/27')
# 3) 空手時依動能選：0050 與那斯達克規則，誰 63 天漲多就抱誰
twc=ff(TW_,DT) if False else None
rn=np.r_[0,np.diff(eNQ)/eNQ[:-1]]
print('\n對照（那斯達克規則用主參數：波動 40%、200 日線、外資 z ×1.25／×0.5）：')
for lab,f in (('空手時只抱一半 0050',lambda: 0.5*(r50-rt)),('空手時一半那斯達克、不抱 0050',lambda: 0.5*rn),('空手時 0050 照抱＋一半那斯達克',lambda: (r50-rt)+0.5*rn),('空手時一半那斯達克、一半 0050',lambda: 0.5*rn+0.5*(r50-rt)),('空手時全部那斯達克',lambda: rn)):
    print(f'  {lab:<22}', S(np.cumprod(1+np.where(busy,rt,f()))))
import collections
cb=np.where(busy,rt,0.5*rn+0.5*(r50-rt)); yy=collections.defaultdict(lambda:[1,1])
for i in range(1,len(DT)): yy[DT[i][:4]][0]*=1+r50[i]; yy[DT[i][:4]][1]*=1+cb[i]
print('  逐年（現在／空手時一半那斯達克）：'+'  '.join(f'{y} {a*100-100:+.0f}/{b*100-100:+.0f}%' for y,(a,b) in sorted(yy.items())))
e_=np.cumprod(1+cb); dd=e_/np.maximum.accumulate(e_)-1; k=int(np.argmin(dd)); p=int(np.argmax(e_[:k+1])); print('  最大回檔期間',DT[p],'→',DT[k])
# 那斯達克部位在場時間、空手日裡有多少天真的抱那斯達克
wn=np.array([W_NQ[max(bisect.bisect_left(D,d)-1,0)] for d in DT])
print(f'  台指空手的日子 {np.sum(~busy)} 天，其中那斯達克規則有部位 {np.sum((~busy)&(wn>0))} 天；平均槓桿 {wn[(~busy)&(wn>0)].mean():.2f} 倍')
print('  現在：IXIC', NQ[-1]['d'], round(NQ[-1]['c']), '200 日線', round(NQ[-1]['ma200']), '20 日波動', round(sig20[-1]*100,1), '%，權重', round(W_NQ[-1],2))
