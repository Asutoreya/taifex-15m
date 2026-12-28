"""B4 (1) 是不是剛好挑到好的三個：同一套「站上 100 日線才抱」放到別的期貨 (2) 進出次數 (3) 整口、最低資金 (4) 只抱便宜的組合。"""
from legs import *
import os,itertools
P=sorted(x[:-4] for x in os.listdir(C+'adjusted_prices_csv')); bad=('micro','mini','LARGE','SMALL','VIX','V2X'); S={}
for n in P:
    if any(b in n for b in bad) or n.startswith('VOL') : continue
    try: r=fut(n)
    except Exception: continue
    if r.index[0]>pd.Timestamp('2001-01-01') or r.index[-1]<pd.Timestamp('2023-06-01') or r['2000':].isna().mean()>.1 or r.abs().max()>.6: continue
    s=leg(own(r),r,cost=2e-4)[0]['2000':'2024-03']; S[n]=(st(s)[1],st(leg(own(r),r,cost=2e-4,always=True)[0]['2000':'2024-03'])[1],s)
v=np.array([x[0] for x in S.values()]); print(len(S),'個期貨 做多趨勢夏普 中位 %.2f，25/75%% %.2f/%.2f，為正 %.0f%%；一直抱 中位 %.2f'%(np.median(v),*np.percentile(v,[25,75]),(v>0).mean()*100,np.median([x[1] for x in S.values()])))
M=pd.concat({k:x[2] for k,x in S.items()},axis=1).fillna(0); rng=np.random.default_rng(0); q=[st(M.iloc[:,rng.choice(M.shape[1],3,replace=False)].sum(axis=1))[1] for _ in range(1500)]
D=three(); me=st(D.sum(axis=1)['2000':'2024-03'])[1]; print('隨便挑三個的夏普 中位 %.2f，10/90%% %.2f/%.2f；我們的三腳 %.2f 排第 %.0f 百分位'%(np.median(q),*np.percentile(q,[10,90]),me,(np.array(q)<me).mean()*100))
print('全部一起做（每個同風險）夏普 %.2f'%st(M.mean(axis=1))[1])
# 真的做得到的口數
fx=33.045; eur=y('eurusd').iloc[-1]; gl=332.44/.0913*1.20565*fx; print('EUR',eur,'黃金1口 %.0f 微型歐元1口 %.0f'%(gl,12500*eur*fx))
lots={'金':gl,'美元':12500*eur*fx,'債':10000*1.12*fx}      # 債＝微型超長 10 年公債 MTN，面額 1 萬美元，價格先用約 112
own_=lambda r:leg(own(r.dropna()),r,cost=0)
R={'金':GOLD,'美元':USD,'債':BOND}; W={k:own_(r)[1]['2000':] for k,r in R.items()}
print('每年換方向次數',{k:round(float((W[k]>0).astype(int).diff().abs().sum()/2/27),1) for k in W},'在場比例',{k:round(float((W[k]>0).mean()),2) for k in W},'抱著時平均倍數',{k:round(float(W[k][W[k]>0].mean()),2) for k in W})
for tv in(.05,.10):
    for Cap in(1e6,1.5e6,2e6,3e6,5e6):
        o={}; tot=0
        for k in R:
            w=W[k]*tv/.1; L=(w*Cap/lots[k]).round(); wr=L*lots[k]/Cap; h=w>0
            # 口數不是每天調：差 1 口以上而且超過 25% 才調
            o[k]='理想 %.1f 口、做成 0 口 %.0f%%、大小誤差 %.0f%%'%((w*Cap/lots[k])[h].mean(),(L[h]==0).mean()*100,((wr-w).abs()[h]/w[h]).mean()*100); r=R[k].reindex(w.index); tot=tot+(wr*r-wr.diff().abs().fillna(0)*3e-4).reindex(D.index).fillna(0)
        print('波動%.0f%% 資金%.0f萬'%(tv*100,Cap/1e4),f(tot['2000':]),o)
now={k:(own(r.dropna()).iloc[-1]>own(r.dropna()).rolling(100).mean().iloc[-1]) for k,r in R.items()}; print('現在方向',now)
