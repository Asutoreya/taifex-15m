"""獨立重算（不用 eng.py／numba，自己從 1 分K 用純 Python 重寫）：A 跳空＋09:05 確認、B 60分K KD。"""
import numpy as np, json, collections, os
W=os.environ.get('TECHW',os.path.join(os.path.dirname(os.path.abspath(__file__)),'_cache'))+'/'
NA=int(os.environ.get('ATRN','20'))
z=np.load(W+'tx1m.npz',allow_pickle=False); dates=[str(x) for x in z['dates']]; syn=set(z['syn'].tolist()); sett=set(z['sett'].tolist()); st=json.load(open(W+'state.json'))
day,ses,key=z['day'].astype(int).tolist(),z['ses'].astype(int).tolist(),z['key'].astype(int).tolist(); o,h,l,c=(z[k].tolist() for k in 'ohlc'); n=len(o); nd=len(dates)
rng={}                                                                    # (交易日,盤) → [起,迄]
for i in range(n):
    k=(day[i],ses[i]); 
    if k in rng: rng[k][1]=i
    else: rng[k]=[i,i]
dc={};tr=[];atr={};prev=None
ds=[d for d in range(nd) if (d,1) in rng]
for d in ds:
    a,b=rng[(d,1)]; hi=max(h[a:b+1]); lo=min(l[a:b+1]); cl=c[b]; t=hi-lo if prev is None else max(hi-lo,abs(hi-prev),abs(lo-prev)); tr.append(t); dc[d]=(o[a],hi,lo,cl,prev); atr[d]=sum(tr[-NA:])/NA if len(tr)>=NA else None; prev=cl
pos={d:i for i,d in enumerate(ds)}
def patr(d):                                                              # 前一個交易日收盤時的 ATR
    return atr.get(d-1)
okday=lambda d:(d,1) in rng and d not in syn and rng[(d,1)][1]-rng[(d,1)][0]>240
def endidx(d):                                                            # 日盤最晚 13:44（結算日 13:29）
    if not okday(d): return None
    a,b=rng[(d,1)]; k=809 if d in sett else 824
    for i in range(a,b+1):
        if key[i]>=k: return i
flatd=lambda d:st.get(dates[d],['x'])[0] in('flat','0050')
intr=set(x[0] for x in json.load(open(W+'intraday_exit.json')))
pre=lambda d:d-1
sig=[]
# --- A
for d in ds:
    if d<65 or not okday(d) or patr(d) is None: continue
    a,b=rng[(d,1)]; A_=patr(d); nt=rng.get((d,0)); ref=c[nt[1]] if nt and nt[1]-nt[0]>500 else dc[d][4]; g=(o[a]-ref)/A_
    if abs(g)<=.2: continue
    i=next(j for j in range(a,b+1) if key[j]>=600); s=1 if g>0 else -1
    if (c[i]-o[a])*s<=0: continue
    j=next((q for q in range(a,b+1) if key[q]>=601),None); sig.append((j,s,.75,1.5,endidx(d),'A',d))
# --- B：60 分K（日夜盤），KD(9,3,3)
bars=[];cur=None
for i in range(n):
    b0=525 if ses[i]==1 else -540; k=(day[i],ses[i],(key[i]-1-b0)//60)
    if k!=cur: bars.append([k,i,i,h[i],l[i]]); cur=k
    else: q=bars[-1]; q[2]=i; q[3]=max(q[3],h[i]); q[4]=min(q[4],l[i])
K=50.;pk=None
for m,(k,i0,i1,hh,ll) in enumerate(bars):
    old=K
    if m>=8:
        H=max(x[3] for x in bars[m-8:m+1]); L=min(x[4] for x in bars[m-8:m+1]); r=100*(c[i1]-L)/(H-L) if H>L else 50.; K=K*2/3+r/3
    if m<=250 or i1+1>=n: continue
    s=1 if K>80>=old else -1 if K<20<=old else 0
    if not s: continue
    d,se,q=k; endmin=(525 if se==1 else -540)+(q+1)*60
    if se==1 and endmin>=825: continue
    if se==0 and (endmin>=300 or endmin>0): continue                      # 半夜與每盤最後一根不做
    j=i1+1; d2=day[j]; e=endidx(min(d2+1,nd-1))
    if e is None or patr(d2) is None or patr(d2)/dc[pre(d2)][3]>.02: continue
    sig.append((j,s,.75,.5,e,'B',d2))
sig.sort(key=lambda x:x[0])
def play(flat):
    busy=-1; out=[]
    for j,s,sl,tp,e,tag,d in sig:
        if e<=j or j<=busy: continue
        sd=d if ses[j]==1 else d-1
        if flat:
            if not flatd(sd) or (ses[j]==1 and dates[d] in intr): continue
            x=sd+1 if ses[j]==1 else d                                    # 規則下一次進場那天的 08:46 前出場
            while x<nd and not (dates[x] in st and not flatd(x)): x+=1
            if x<nd and (x,1) in rng: e2=min(e,rng[(x,1)][0])
            else: e2=e
            if e2<=j: continue
        else: e2=e
        A_=patr(d); px=o[j]; stop=px-s*sl*A_; tgt=px+s*tp*A_; i=j
        while True:
            if i>j and (o[i]-stop)*s<=0: out_=o[i]; why='SL'; break
            if i>j and (o[i]-tgt)*s>0: out_=o[i]; why='TP'; break
            bad=l[i] if s>0 else h[i]; good=h[i] if s>0 else l[i]
            if (bad-stop)*s<=0: out_=stop; why='SL'; break
            if (good-tgt)*s>=.00003*px: out_=tgt; why='TP'; break
            if i>=e2: out_=c[i]; why='T'; break
            i+=1
        busy=i; out.append((dates[d],tag,s,px,out_,why,(s*(out_/px-1)-.00025)/(A_/px)))
    return out
for nm,f in (('空手',True),('全部',False)):
    T=play(f); x=np.array([q[-1] for q in T]); eq=np.cumsum(x); dd=(eq-np.maximum.accumulate(np.r_[0,eq])[1:]).min(); print(nm,len(x),'筆 勝%.1f%% 每筆%+.4f 回檔%.1f'%(100*(x>0).mean(),x.mean(),dd),collections.Counter(q[5] for q in T),collections.Counter(q[1] for q in T))
    if f: json.dump(T,open(W+'indep_flat.json','w'))

