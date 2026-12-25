"""夜盤單放到『抱 0050 的晚上』＋『要和 13:45→美股開盤同方向』：我自己的引擎獨立做一次。
① 固定規則各種晚上 ② 鄰近參數整片 ③ 同一個濾網在空手夜有沒有幫助 ④ 整個搜尋（晚上種類 × 濾網 × 門檻 × 分鐘 × 停損）平移校正 ⑤ 前後段、拿掉最好 5 筆、成本加倍、晚 5 分鐘。"""
import warnings; warnings.filterwarnings('ignore')
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/w')
from sz0 import *
f0=pd.read_csv(PK+'free.csv').set_index('date'); st=pd.read_csv(PK+'state.csv').set_index('date'); M5=np.zeros(ND,bool); W5=np.zeros(ND)
for d,r in f0.iterrows():
    if d in DIX and r.eve in st.index and d in st.index and st.state[r.eve]=='0050' and st.state[d]=='0050' and r.nextcal and r.usopen: M5[DIX[d]]=True; W5[DIX[d]]=st.w0050[r.eve]
a=np.arange(ND); u=np.where(DST,390,450); p0=nO[a,u]; PCl=np.r_[np.nan,day_c[:-1]] if 'day_c' in globals() else PC; G=(p0-PC)/PA; base=HASN&np.isfinite(p0)&np.isfinite(PA)&np.isfinite(day_o)&np.isfinite(G)
def both(mm,sl,delay=0,cost=COST):
    r=np.flatnonzero(base&np.isfinite(nO[a,u+mm+delay])); e=(u+mm+delay)[r]; en=nO[r,e]; out=[]
    for s in (1,-1):
        R=walk(nO,nH,nL,nC,r,e,np.full(len(r),839),np.full(len(r),s,np.int64),sl*PA[r],np.zeros(len(r))); p=R[:,0].copy(); h=R[:,1]==0; p[h]=(s*(day_o[r]-en))[h]; z=np.full(ND,np.nan); z[r]=p/PA[r]-cost*en/PA[r]; out.append(z)
    return out
def sg(mm,th,tg=0.,f=0):
    q=(nO[a,u+mm]-p0)/PA; s=np.where(np.abs(q)>th,np.sign(q),0); 
    if f: s=np.where((np.abs(G)>tg)&(np.sign(G)==f*s),s,0)
    return np.where(base&np.isfinite(q),s,0)
pn=lambda s,B:np.where(s>0,B[0],np.where(s<0,B[1],np.nan)); fin=lambda x:x[np.isfinite(x)]
g=lambda x:(lambda x:'%4d筆 勝%4.1f%% %+.3f t%5.2f'%(len(x),100*(x>0).mean(),x.mean(),tstat(x)) if len(x)>5 else '%d筆'%len(x))(fin(x))
KN=np.array([d>='2017-05-16' for d in DATES]); OTH=KN&base&~NF&~M5; dt=np.array(DATES); MS=(('空手夜',NF),('抱0050夜',M5),('其他夜（有台指單等）',OTH),('全部',KN&base))
MM=(15,20,30,45,60,75); TH=(.05,.1,.15,.2,.25); TG=(0.,.1,.2,.3); SL=(.5,.75,1.); BB={(mm,sl):both(mm,sl) for mm in MM for sl in SL}
if __name__=='__main__':
    print('① 30 分 >.15 停損 .75')
    for lab,f in (('同向',1),('不看方向',0),('反向',-1)):
        x=pn(sg(30,.15,0.,f),BB[(30,.75)]); print(' ',lab,' ｜ '.join('%s %s'%(n,g(x[m])) for n,m in MS))
    print('② 鄰近整片（中位平均、正的比例、t 中位）')
    for lab,f in (('同向',1),('不看方向',0),('反向',-1)):
        for n,m in MS:
            A=[fin(pn(sg(mm,th,tg,f),BB[(mm,sl)])[m]) for mm in MM for th in TH for tg in (TG if f else (0.,)) for sl in SL]; A=[v for v in A if len(v)>14]; mu=np.array([v.mean() for v in A]); print('  %s %-12s %3d組 %+.3f 正%3.0f%% t中位%5.2f 最高%.2f'%(lab,n,len(A),np.median(mu),100*(mu>0).mean(),np.median([tstat(v) for v in A]),max(tstat(v) for v in A)))
    x=pn(sg(30,.15,0.,1),BB[(30,.75)]); z=x[M5]; d=dt[M5]; k=np.isfinite(z); z,d=z[k],d[k]; print('⑤ 抱0050夜 同向：前半',g(z[d<'2022']),'｜後半',g(z[d>='2022']),'｜拿掉最好5筆 %+.3f'%np.sort(z)[:-5].mean(),'｜成本×2',g(pn(sg(30,.15,0.,1),both(30,.75,cost=2*COST))[M5]),'｜晚5分',g(pn(sg(30,.15,0.,1),both(30,.75,delay=5))[M5]),'｜晚10分',g(pn(sg(30,.15,0.,1),both(30,.75,delay=10))[M5])); print('  逐年',{int(y):(len(v),round(v.sum(),1)) for y,v in pd.Series(z).groupby([int(i[:4]) for i in d])})
    s=sg(30,.15,0.,1); print('  做多',g(x[M5&(s>0)]),'做空',g(x[M5&(s<0)]))
    # ④ 平移校正：訊號整串（含濾網）往後平移，抱 0050 夜與空手夜各自取最大 t
    ix=np.flatnonzero(KN&base); n=len(ix); FAM=[(mm,th,tg,f,sl) for mm in MM for th in TH for f in (1,0,-1) for tg in (TG if f else (0.,)) for sl in SL]; SG=np.array([sg(mm,th,tg,f)[ix] for mm,th,tg,f,sl in FAM]).astype(np.int8); LL=np.nan_to_num(np.array([BB[(mm,sl)][0][ix] for mm,th,tg,f,sl in FAM]).astype(np.float32)); SS=np.nan_to_num(np.array([BB[(mm,sl)][1][ix] for mm,th,tg,f,sl in FAM]).astype(np.float32)); m5=M5[ix]; m0=NF[ix]
    def T(S_,m):
        P=np.where(S_>0,LL,np.where(S_<0,SS,0))[:,m]; c=(S_[:,m]!=0).sum(1); mu=P.sum(1)/np.maximum(c,1); v=(P**2).sum(1)/np.maximum(c,1)-mu**2; return np.where(c>=25,mu/np.sqrt(np.maximum(v,1e-9)/np.maximum(c,1)),-9)
    t5,t0=T(SG,m5),T(SG,m0); fi=FAM.index((30,.15,0.,1,.75)); print('④ 家族',len(FAM),'組；抱0050夜 固定規則 t %.2f、最好 t %.2f %s'%(t5[fi],t5.max(),FAM[int(t5.argmax())])); rng=np.random.default_rng(3); K=rng.choice(np.arange(20,n-20),400,replace=False); mx=[];one=[]
    for k in K: q=T(np.roll(SG,k,1),m5); mx.append(q.max()); one.append(q[fi])
    mx=np.array(mx); one=np.array(one); print('  固定規則單獨看 p %.3f；整個家族校正後 p %.3f（固定規則的 t 和假訊號家族最好的比）；家族最好 p %.3f；假訊號家族最好 t 中位 %.2f'%((one>=t5[fi]).mean(),(mx>=t5[fi]).mean(),(mx>=t5.max()).mean(),np.median(mx)))
