"""純技術面方法庫。每個方法回傳 [(名稱, i0, side, 最晚出場索引, 屬於哪個交易日)]；停損停利另外配。只用進場前已知的資料。"""
from eng import *
import datetime as dt, warnings; warnings.filterwarnings('ignore')
SYN=set(z['syn'].tolist())
full=np.array([D0[d]>=0 and D1[d]-D0[d]>240 and d not in SYN for d in range(ND)]); hasn=np.array([N0[d]>=0 and N1[d]-N0[d]>500 for d in range(ND)])
DD=np.flatnonzero(full&(np.arange(ND)>=65)); A=PA                      # 可做的日盤日
sg=np.sign
END=np.array([at(d,1,824)[0] if full[d] else -1 for d in range(ND)]); END=np.where(np.isin(np.arange(ND),list(SETT))&full,np.array([at(d,1,809)[0] if full[d] else -1 for d in range(ND)]),END)   # 日盤最晚 13:44 出（結算日 13:29）
NEND=np.array([N1[d]-1 if hasn[d] else -1 for d in range(ND)])                     # 夜盤最晚 04:59 出
def cl(d,s,k):                                                           # (日,盤,分鐘結束) 收盤價；沒有＝nan
    i=at(d,s,k); return np.where(i>=0,C[np.maximum(i,0)],np.nan)
def nx(d,s,k):                                                           # 那一分鐘結束後的下一分鐘索引
    i=at(d,s,np.asarray(k)+1); return i
nC=np.where(hasn,C[np.maximum(N1,0)],np.nan); nO=np.where(hasn,O[np.maximum(N0,0)],np.nan); dO=np.where(full,O[np.maximum(D0,0)],np.nan)
REF=np.where(np.isfinite(nC),nC,PC)                                      # 開盤前最後一個成交價：有夜盤用 05:00，沒有用前一天 13:45
def dst(d):
    x=dt.date.fromisoformat(DATES[d]); a=dt.date(x.year,3,8); a+=dt.timedelta((6-a.weekday())%7); b=dt.date(x.year,11,1); b+=dt.timedelta((6-b.weekday())%7); return a<=x<b
US=np.array([-150 if dst(d) else -90 for d in range(ND)])
def pack(name,d,i0,side,dl):
    ok=(i0>=0)&(side!=0)&np.isfinite(A[d])&(dl>=0); return (name,i0[ok].astype(np.int64),side[ok].astype(np.int64),dl[ok].astype(np.int64),d[ok])
F=[]
# ---- 日盤：跳空順勢／逆勢
def gapfam():
    r=[]
    for ref,nm in ((REF,'新跳空'),(PC,'總跳空')):
        g=(dO[DD]-ref[DD])/A[DD]
        for th in (0,.05,.1,.15,.2,.3,.5):
            for sd,t in ((1,'順'),(-1,'逆')): s=np.where(abs(g)>th,sg(g)*sd,0); r.append(pack(f'跳空{t}勢|{nm}|>{th}|08:46',DD,nx(DD,1,526),s,END[DD]))
    return r
# ---- 日盤：某個時間點的動能（順／逆）
def mom():
    r=[]
    for k,t in ((530,'08:50'),(540,'09:00'),(555,'09:15'),(570,'09:30'),(600,'10:00'),(630,'10:30'),(660,'11:00'),(720,'12:00'),(780,'13:00')):
        p=cl(DD,1,k); 
        for ref,nm in ((dO,'今開'),(PC,'昨收'),(REF,'夜收')):
            x=(p-ref[DD])/A[DD]
            for th in (0,.1,.2,.3,.5):
                for sd,tt in ((1,'順'),(-1,'逆')): r.append(pack(f'時段動能{tt}|{t}對{nm}|>{th}',DD,nx(DD,1,k),np.where(abs(x)>th,sg(x)*sd,0),END[DD]))
    return r
# ---- 日盤：開盤區間突破（5 分K 收盤突破）
B5=Bars(5,'day'); 
def firstbreak(hi,lo,frm,to,mode):
    """每天第一次 5 分K 收盤突破 hi 或跌破 lo（時間 frm～to 之間收的 K）。回傳每個 DD 的 (索引, 方向)。mode：1 順 -1 逆"""
    i0=np.full(len(DD),-1); s=np.zeros(len(DD)); st=np.searchsorted(B5.day,DD); en=np.searchsorted(B5.day,DD,'right')
    for j in range(len(DD)):
        for b in range(st[j],en[j]):
            k=B5.k1[b]
            if k<=frm or k>to: continue
            c=B5.c[b]
            if c>hi[j] or c<lo[j]:
                i0[j]=B5.i1[b]+1; s[j]=mode*(1 if c>hi[j] else -1); break
    return i0,s
def rng(k):
    a=D0[DD]; b=at(DD,1,525+k); return np.array([H[x:y+1].max() for x,y in zip(a,b)]),np.array([L[x:y+1].min() for x,y in zip(a,b)])
def orb():
    r=[]
    for k in (5,15,30,45,60):
        hi,lo=rng(k)
        for to,tt in ((660,'11點前'),(780,'13點前')):
            i,s=firstbreak(hi,lo,525+k,to,1); r.append(pack(f'開盤區間突破|{k}分|{tt}',DD,i,s,END[DD]))
            g=sg(dO[DD]-REF[DD]); r.append(pack(f'開盤區間突破|{k}分|{tt}|順跳空',DD,i,np.where(s==g,s,0),END[DD]))
            m=sg(PC[DD]-lag(sma(Dd.c,20))[DD]); r.append(pack(f'開盤區間突破|{k}分|{tt}|順月線',DD,i,np.where(s==m,s,0),END[DD]))
    return r
# ---- 日盤：昨日高低、CDP
def levels():
    r=[]; ph,pl,pc=PH[DD],PL[DD],PC[DD]
    cdp=(ph+pl+2*pc)/4; ah,nh,nl,al=cdp+(ph-pl),2*cdp-pl,2*cdp-ph,cdp-(ph-pl)
    for hi,lo,nm in ((ph,pl,'昨日高低'),(ah,al,'CDP 追買追賣'),(nh,nl,'CDP 賣出買進')):
        for to,tt in ((660,'11點前'),(780,'13點前')):
            for m,t in ((1,'順'),(-1,'逆')): i,s=firstbreak(hi,lo,525,to,m); r.append(pack(f'關卡{t}|{nm}|{tt}',DD,i,s,END[DD]))
    # 假突破：先收過昨高、再收回昨高下 → 反向
    i0=np.full(len(DD),-1); s=np.zeros(len(DD)); st=np.searchsorted(B5.day,DD); en=np.searchsorted(B5.day,DD,'right')
    for j in range(len(DD)):
        up=dn=False
        for b in range(st[j],en[j]):
            if B5.k1[b]>780: break
            c=B5.c[b]
            if up and c<ph[j]: i0[j]=B5.i1[b]+1; s[j]=-1; break
            if dn and c>pl[j]: i0[j]=B5.i1[b]+1; s[j]=1; break
            up|=B5.h[b]>ph[j]; dn|=B5.l[b]<pl[j]
    r.append(pack('關卡逆|昨日高低假突破',DD,i0,s,END[DD]))
    return r
# ---- 日盤：窄幅、內包之後的突破
def narrow():
    r=[]; R=Dd.h-Dd.l; nr4=R<=rmin(np.nan_to_num(R,nan=9e9),4); nr7=R<=rmin(np.nan_to_num(R,nan=9e9),7); ins=(Dd.h<lag(Dd.h))&(Dd.l>lag(Dd.l))
    for m,nm in ((nr4,'NR4'),(nr7,'NR7'),(ins,'內包K')):
        ok=m[DD-1]
        for k in (15,30): hi,lo=rng(k); i,s=firstbreak(hi,lo,525+k,780,1); r.append(pack(f'窄幅後突破|{nm}|開盤{k}分區間',DD,i,np.where(ok,s,0),END[DD]))
        i,s=firstbreak(PH[DD],PL[DD],525,780,1); r.append(pack(f'窄幅後突破|{nm}|昨日高低',DD,i,np.where(ok,s,0),END[DD]))
    return r
# ---- 夜盤：美股開盤動能、夜盤開盤區間、延續日盤
NN=np.flatnonzero(hasn&(np.arange(ND)>=65)&np.isfinite(A))
def night():
    r=[]; u=US[NN]; p0=cl(NN,0,u)
    for mm in (15,30,60,90):
        x=(cl(NN,0,u+mm)-p0)/A[NN]
        for th in (0,.05,.1,.15,.2):
            for sd,t in ((1,'順'),(-1,'逆')): r.append(pack(f'美股開盤動能{t}|{mm}分|>{th}',NN,nx(NN,0,u+mm),np.where(abs(x)>th,sg(x)*sd,0),NEND[NN]))
    x=(p0-nO[NN])/A[NN]
    for th in (0,.1,.2,.3):
        for sd,t in ((1,'順'),(-1,'逆')): r.append(pack(f'夜盤前段{t}|15:00到美股開盤|>{th}',NN,nx(NN,0,u),np.where(abs(x)>th,sg(x)*sd,0),NEND[NN]))
    dm=(PC[NN]-PO[NN])/A[NN]; dt_=(PC[NN]-lag(Dd.c,2)[NN])/A[NN]
    for x,nm in ((dm,'日盤開到收'),(dt_,'昨收到今收')):
        for th in (0,.3,.6,1.):
            for sd,t in ((1,'順'),(-1,'逆')): r.append(pack(f'夜盤{t}日盤|{nm}|>{th}',NN,nx(NN,0,-539),np.where(abs(x)>th,sg(x)*sd,0),NEND[NN]))
    return r
# ---- 抱過夜：13:44 進，隔天開盤附近出
def overnight():
    r=[]; d=np.flatnonzero(full&(np.arange(ND)>=65)); d=d[d<ND-1]; d=d[full[d+1]]; i0=END[d]; dl=at(d+1,1,526); ibs=(Dd.c-Dd.l)/(Dd.h-Dd.l+1e-9)
    c13=C[at(d,1,820)]; hh=np.array([H[a:b].max() for a,b in zip(D0[d],i0)]); ll=np.array([L[a:b].min() for a,b in zip(D0[d],i0)]); ib=(c13-ll)/(hh-ll+1e-9); day=(c13-PC[d])/A[d]; m20=lag(sma(Dd.c,20))[d]; m60=lag(sma(Dd.c,60))[d]
    con={'每天做多':np.ones(len(d)),'收在高檔做多':ib>.7,'收在低檔做多':ib<.3,'收在低檔做空':-(ib<.3).astype(int),'月線上做多':c13>m20,'季線上做多':c13>m60,'季線下做空':-(c13<m60).astype(int),'當天漲>0.5做多':day>.5,'當天跌>0.5做多':day<-.5,'當天跌>0.5做空':-(day<-.5).astype(int),'順當天方向':sg(day)}
    for k,s in con.items(): r.append(pack(f'隔夜單|{k}',d,i0,np.asarray(s,float),dl))
    return r
# ---- 日K 波段：超賣反彈、連跌、突破；隔天 08:46 進，最多抱 n 天，日盤收盤條件出場用「最晚 n 天」近似
def swing_d():
    r=[]; d=np.flatnonzero(full&(np.arange(ND)>=65)); d=d[d<ND-6]; p=d-1; c=Dd.c; m5,m20,m60=sma(c,5),sma(c,20),sma(c,60); ibs=(c-Dd.l)/(Dd.h-Dd.l+1e-9); cc=np.where(np.isfinite(c),c,np.nanmean(c)); R2=rsi(cc,2); R14=rsi(cc,14); r3=(c-lag(c,3))/lag(Dd.atr,3); dn3=(c<lag(c))&(lag(c)<lag(c,2))&(lag(c,2)<lag(c,3)); up3=(c>lag(c))&(lag(c)>lag(c,2))&(lag(c,2)>lag(c,3)); hh20=c>lag(rmax(np.nan_to_num(Dd.h,nan=0),20)); ll20=c<lag(rmin(np.nan_to_num(Dd.l,nan=9e9),20)); hh10=c>lag(rmax(np.nan_to_num(Dd.h,nan=0),10)); ll10=c<lag(rmin(np.nan_to_num(Dd.l,nan=9e9),10))
    con={'RSI2<10買':R2<10,'RSI2<10且季線上買':(R2<10)&(c>m60),'RSI2>90空':-(R2>90).astype(int),'RSI2>90且季線下空':-((R2>90)&(c<m60)).astype(int),'IBS<0.2買':ibs<.2,'IBS<0.2且月線上買':(ibs<.2)&(c>m20),'IBS>0.8空':-(ibs>.8).astype(int),'連跌3天買':dn3,'連漲3天空':-up3.astype(int),'連漲3天買':up3,'連跌3天空':-dn3.astype(int),'3天跌2ATR買':r3<-2,'3天漲2ATR買':r3>2,'突破20日高買':hh20,'跌破20日低空':-ll20.astype(int),'突破10日高買':hh10,'跌破10日低空':-ll10.astype(int),'月線上買':c>m20,'月線下空':-(c<m20).astype(int),'5日線上買':c>m5,'5日線下空':-(c<m5).astype(int),'RSI14<30買':R14<30,'RSI14>70空':-(R14>70).astype(int)}
    for nm,s in con.items():
        for n in (1,2,3,5):
            e=np.minimum(d+n-1,ND-1); dl=END[e]; ok=dl>=0; dd=d[ok]; r.append(pack(f'日K波段|{nm}|抱{n}天',dd,nx(dd,1,526),np.asarray(s,float)[p][ok],dl[ok]))
    return r
# ---- 15/30/60 分K：均線、布林、RSI、通道（訊號K收盤後下一分鐘進），最多抱 h 根或到盤尾
def barsys():
    r=[]
    for tf,ses in ((5,'day'),(15,'day'),(15,'all'),(30,'all'),(60,'all'),(60,'day')):
        b=Bars(tf,ses); c=b.c; n=b.n; a=atr(b.h,b.l,c,14); m5,m20,m60,m120,m240=(sma(c,k) for k in (5,20,60,120,240)); sd=std(c,20); zc=(c-m20)/sd; R14=rsi(c,14); R6=rsi(c,6); hh=lag(rmax(b.h,20)); ll=lag(rmin(b.l,20)); up=(c>m60)&(m60>lag(m60,3)); dn=(c<m60)&(m60<lag(m60,3)); e12,e26=ema(c,12),ema(c,26); mac=e12-e26; sigl=ema(mac,9); v20=sma(b.v.astype(float),20)
        x=lambda f,g:(f>g)&(lag(f)<=lag(g))
        con={'5/20金叉死叉':np.where(x(m5,m20),1,np.where(x(-m5,-m20),-1,0)),'20/60金叉死叉':np.where(x(m20,m60),1,np.where(x(-m20,-m60),-1,0)),'MACD交叉':np.where(x(mac,sigl),1,np.where(x(-mac,-sigl),-1,0)),'布林外逆勢':np.where((zc<-2)&(lag(zc)>=-2),1,np.where((zc>2)&(lag(zc)<=2),-1,0)),'布林外逆勢順60MA':np.where((zc<-2)&(lag(zc)>=-2)&(m60>lag(m60,3)),1,np.where((zc>2)&(lag(zc)<=2)&(m60<lag(m60,3)),-1,0)),'布林外順勢':np.where((zc>2)&(lag(zc)<=2),1,np.where((zc<-2)&(lag(zc)>=-2),-1,0)),'布林縮口順勢':np.where((zc>2)&(lag(zc)<=2)&(sd/a<.8),1,np.where((zc<-2)&(lag(zc)>=-2)&(sd/a<.8),-1,0)),'RSI14超賣超買':np.where((R14<30)&(lag(R14)>=30),1,np.where((R14>70)&(lag(R14)<=70),-1,0)),'RSI6極端':np.where((R6<15)&(lag(R6)>=15),1,np.where((R6>85)&(lag(R6)<=85),-1,0)),'20根突破':np.where((c>hh)&(lag(c)<=lag(hh)),1,np.where((c<ll)&(lag(c)>=lag(ll)),-1,0)),'20根突破放量':np.where((c>hh)&(b.v>1.5*lag(v20)),1,np.where((c<ll)&(b.v>1.5*lag(v20)),-1,0)),'順60MA拉回20MA':np.where(up&(b.l<=m20)&(c>m20)&(c>b.o),1,np.where(dn&(b.h>=m20)&(c<m20)&(c<b.o),-1,0)),'站上跌破60MA':np.where(x(c,m60),1,np.where(x(-c,-m60),-1,0)),'站上跌破240MA':np.where(x(c,m240),1,np.where(x(-c,-m240),-1,0)),'吞噬順60MA':np.where(up&(c>lag(b.h))&(lag(c)<lag(b.o)),1,np.where(dn&(c<lag(b.l))&(lag(c)>lag(b.o)),-1,0)),'連三K順60MA':np.where(up&(c>lag(c))&(lag(c)>lag(c,2))&(lag(c,2)>lag(c,3)),1,np.where(dn&(c<lag(c))&(lag(c)<lag(c,2))&(lag(c,2)<lag(c,3)),-1,0))}
        hold=((None,'當盤出'),) if tf==5 else ((None,'當盤出'),(1,'隔日收'),(3,'最多3天'))
        for nm,s in con.items():
            j=np.flatnonzero((s!=0)&np.isfinite(m240)&np.isfinite(a)); j=j[b.i1[j]+1<N]; i0=b.i1[j]+1; d=DAY[i0]; 
            same=(DAY[i0]==b.day[j])&(SES[i0]==b.ses[j])                 # 當盤最後一根收完就不進（下一分鐘是下一盤）
            for h,ht in hold:
                if h is None:
                    e=np.where(SES[i0]==1,END[d],NEND[d]); ok=same&(e-i0>=30)
                else: q=np.minimum(d+h,ND-1); e=END[q]; ok=e>=0
                ok&=np.isfinite(A[d]); r.append((f'{tf}分K{"日" if ses=="day" else "全"}|{nm}|{ht}',i0[ok],s[j][ok].astype(np.int64),e[ok],d[ok]))
    return r
FAMS=dict(gap=gapfam,mom=mom,orb=orb,levels=levels,narrow=narrow,night=night,overnight=overnight,swing=swing_d,bars=barsys)
SLS=(.2,.35,.5,.75,1.,1.5); TPS=(0,.25,.5,.75,1.,1.5,2.)                # 都是「昨天的 ATR14」的倍數
def allsig():
    S=[]
    for k,f in FAMS.items():
        q=f(); S+=[(k,)+x for x in q]
    return S
