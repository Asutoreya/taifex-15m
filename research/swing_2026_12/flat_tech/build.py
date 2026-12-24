"""合併：期交所逐筆 1 分K（2011/1/3～2023/3/23）＋永豐 TXFR1 1 分K（之後）→ 近月連續、換月用前一天兩個月份的收盤比例往回調整。
輸出 tx1m.npz：day（交易日序號）、dates、ses（0 夜盤 1 日盤）、key（該分鐘結束，日盤 526～825、夜盤 -539～300，跨午夜）、o h l c（調整後）、raw（調整前收盤）、v。"""
import numpy as np, pandas as pd, glob, os, bisect
W=os.environ.get('TECHW',os.path.join(os.path.dirname(os.path.abspath(__file__)),'_cache'))+'/'
fd=pd.read_csv(W+'txd/fm_tx_daily.csv',dtype={'contract_date':str}); fd=fd[fd.contract_date.str.len()==6]
pos=fd[(fd.trading_session=='position')&(fd.close>0)]
def shio():
    p=W+'shio1m.pkl'
    if os.path.exists(p): return pd.read_pickle(p)
    x=pd.read_csv(os.environ['KLINE']+'/data/shioaji/TXFR1/TXFR1_1m.csv.gz'); x['t']=pd.to_datetime(x.datetime); x.to_pickle(p); return x
X=shio(); m=X.t.dt.hour*60+X.t.dt.minute; X['m']=m; X['cd']=X.t.dt.strftime('%Y-%m-%d')
dayset=set(X.cd[(m>525)&(m<=825)]); 
TD=sorted(set(pos.date)|{d for d in dayset if d>max(pos.date)}|{os.path.basename(f)[:10] for f in glob.glob(W+'m1/*.npy')}); TD=[d for d in TD if d>='2011-01-03']
ix={d:i for i,d in enumerate(TD)}
# 永豐 → 交易日
isday=(X.m>525)&(X.m<=825); isn=(X.m>=901)|(X.m<=300)
base=np.where(X.m>=901,X.cd,(X.t-pd.Timedelta(days=1)).dt.strftime('%Y-%m-%d'))
td=np.where(isday,X.cd,''); nb=np.flatnonzero(isn); td=td.astype(object)
ub={b:(TD[bisect.bisect_right(TD,b)] if bisect.bisect_right(TD,b)<len(TD) else None) for b in set(base[nb])}
td[nb]=[ub[b] for b in base[nb]]
X['td']=td; X['key']=np.where(isday,X.m,np.where(X.m>=901,X.m-1440,X.m)); X['ses']=isday.astype(int)
X=X[(isday|isn)&X.td.notna()&(X.td!='')]
SH={k:g for k,g in X.groupby(['td','ses'],sort=False)}
CUT='2023-03-23'
near={}; rows=[]
for d in TD:
    f=f'{W}m1/{d}.npy'; a=np.load(f) if os.path.exists(f) and d<=CUT else None
    for s in (0,1):
        if a is not None:
            q=a[(a[:,1]<=301) if s==0 else (a[:,1]>520)]
            if len(q)==0: continue
            c=q[:,0].min(); q=q[q[:,0]==c]; k=q[:,1].copy()
            if s==1: k[k==826]=825
            else: k[k==301]=300
            # 合併收盤那一秒
            u,first=np.unique(k,return_index=True)
            if len(u)<len(k):
                r=[]
                for kk in u: z=q[k==kk]; r.append([c,kk,z[0,2],z[:,3].max(),z[:,4].min(),z[-1,5],z[:,6].sum()])
                q=np.array(r)
            else: q=q.copy(); q[:,1]=k
            near[(d,s)]=int(c); rows.append(np.c_[np.full(len(q),ix[d]),np.full(len(q),s),q[:,1:]])
        else:
            g=SH.get((d,s))
            if g is None: continue
            near[(d,s)]=0; rows.append(np.c_[np.full(len(g),ix[d]),np.full(len(g),s),g[['key','open','high','low','close','volume']].to_numpy(float)])
syn=[]
for d in TD:                                     # 沒有盤中資料的日子：用官方日K 補一根（開高低收）＋收盤一根，盤中方法會跳過這些天
    if (d,1) not in near:
        q=pos[(pos.date==d)&(pos.open>0)].sort_values('contract_date')
        if len(q)==0: print('沒有日盤也沒有日K',d); continue
        r=q.iloc[0]; near[(d,1)]=int(r.contract_date); syn.append(d); rows.append(np.array([[ix[d],1,526,r.open,r['max'],r['min'],r.close,1.],[ix[d],1,825,r.close,r.close,r.close,r.close,1.]]))
print('補日K 的日子',syn)
A=np.vstack(rows); print('分鐘數',len(A),'交易日',len(TD),TD[0],TD[-1])
# 近月契約（每個盤別）：官方日K 裡還沒到期的最近月份
byd={d:g for d,g in pos.groupby('date')}
extra={'2026-12-15':{202612:35967.,202701:36112.},'2026-12-16':{202612:36826.,202701:36915.}}
def closes(d):
    r=dict(extra.get(d,{}))
    if d in byd: r={**{int(k):float(v) for k,v in zip(byd[d].contract_date,byd[d].close)},**r}
    return r
cn={}                                           # 日盤近月
for d in TD:
    if (d,1) in near and near[(d,1)]: cn[d]=near[(d,1)]
    else:
        c=closes(d); cn[d]=min(c) if c else None
last=None
for d in TD:                                    # 12/17 以後
    if cn[d] is None: cn[d]=202701 if d>'2026-12-16' else 202612
fac=np.ones((len(TD),2)); f=1.0; rolls=[]
for i in range(len(TD)-1,0,-1):
    fac[i,1]=f
    a,b=cn[TD[i-1]],cn[TD[i]]                   # 昨天日盤 a、今天日盤 b；昨天結算 → 今天夜盤（前一晚 15:00 起）已經是 b
    fac[i,0]=f
    if a!=b:
        c=closes(TD[i-2]) if i>=2 else {}; c2=closes(TD[i-1])
        src=c if a in c and b in c else c2
        r=src[b]/src[a]; f*=r; rolls.append((TD[i-1],a,b,round(src[b]-src[a],1),round((r-1)*1e4,1)))
fac[0]=f
print('換月次數',len(rolls),'最近',rolls[:4]); print('全期調整係數',round(f,4))
o=np.lexsort((A[:,2],A[:,1],A[:,0])); A=A[o]
dd=A[:,0].astype(int); s=A[:,1].astype(int)
# 結算日日盤 13:30 以後不算（永豐那段已經是次月）
sett={TD.index(r[0]) for r in rolls}; bad=np.isin(dd,list(sett))&(s==1)&(A[:,2]>810); print('結算日 13:30 後刪掉',bad.sum()); A=A[~bad]; dd=dd[~bad]; s=s[~bad]
F=fac[dd,s]
np.savez(W+'tx1m.npz',day=dd.astype(np.int32),ses=s.astype(np.int8),key=A[:,2].astype(np.int32),o=A[:,3]*F,h=A[:,4]*F,l=A[:,5]*F,c=A[:,6]*F,raw=A[:,6],v=A[:,7],dates=np.array(TD),cn=np.array([cn[d] or 0 for d in TD]),fac=fac,sett=np.array(sorted(sett)),syn=np.array([ix[d] for d in syn]))
