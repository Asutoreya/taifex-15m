"""規格 1 的 e 與雜項：①拿掉最好一年、②停用線 5 ATR 多久才會喊停、③要多少筆才看得出來、④隔天早上又碰到 gap10、⑤把各種證據合起來的期待值。"""
import sys,pickle; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/ver/s3')
from q1b import *
k=QM.index(30); j=EM.index(30); l=SL.index(.75)
a=[(t,t['R'][j,0 if t['qo'][k]>0 else 1,l]) for t in T if t['us'] and t['gap']==1 and t['cat']=='0050' and abs(t['qo'][k])>.15 and t['G']*t['qo'][k]>0]
r=np.array([x[1] for x in a]); y=np.array([x[0]['y'] for x in a]); print('① 規格文字版',st(r)); print('   拿掉 2019',st(r[y!=2019]),'｜2019 佔總獲利',round(r[y==2019].sum()/r.sum()*100),'%')
rng=np.random.default_rng(3); sd=r.std(ddof=1)
for mu in(-.02,0.,.04,.104):
    n=np.zeros(4000)
    for i in range(4000):
        x=rng.choice(r-r.mean()+mu,1500); c=np.cumsum(x); dd=np.maximum.accumulate(np.r_[0,c])[1:]-c; h=np.flatnonzero(dd>=5); n[i]=h[0]+1 if len(h) else 1500
    print(f'② 真實平均 {mu:+.3f}：從高點掉 5 ATR 中位要 {np.median(n):.0f} 筆＝{np.median(n)/6.8:.0f} 年；10 年內喊停 {np.mean(n<=68)*100:.0f}%')
print('③ 每筆標準差',round(sd,2),'；要用 2 倍標準誤分出 +0.04 和 0 需要',int((2*sd/.04)**2),'筆＝',round((2*sd/.04)**2/6.8),'年')
B=pickle.load(open(S+'ver/s2/base.pkl','rb')); G={t['d']:t for t in B if t['kind']=='g' and t['ok']}
b=[(x[0],x[1],G[x[0]['d']]) for x in a if x[0]['d'] in G]; rr=np.array([(p,q['r']) for _,p,q in b]); print('④ 隔天早上 gap10 也有單',len(b),'/',len(a),'；同方向',sum((t['qo'][k]>0)==(q['s']>0) for t,_,q in b),'；兩張都賠',int(((rr<0).all(1)).sum()),'；合計最差（ATR）',np.round(np.sort(rr.sum(1))[:3],2),'相關',round(np.corrcoef(rr.T)[0,1],2))
# ⑤ 證據合併
E=[('抱 0050 的晚上',r.mean(),sd/len(r)**.5)]
for nm,f in(('空手的晚上',lambda t:t['cat']=='空手'),('其他晚上',lambda t:t['cat'] not in('空手','0050'))):
    s,_=two(lambda t,f=f:t['gap']==1 and f(t)); E.append((nm,s.mean(),s.std(ddof=1)/len(s)**.5))
print('⑤ 同向、隔天就開：',[(n,round(m,3),round(e,3)) for n,m,e in E]); m=np.array([x[1] for x in E]); e=np.array([x[2] for x in E]); w=1/e**2; mu=(w*m).sum()/w.sum(); Q_=(w*(m-mu)**2).sum(); tau2=max(0,(Q_-2)/(w.sum()-(w**2).sum()/w.sum())); w2=1/(e**2+tau2); m2=(w2*m).sum()/w2.sum(); print('   台指三種合併',round(m2,3),'±',round(w2.sum()**-.5,3),'種類之間的差異 tau',round(tau2**.5,3),'→ 抱 0050 那格收縮後',round((m[0]/e[0]**2+m2/max(tau2,1e-6))/(1/e[0]**2+1/max(tau2,1e-6)),3))
for nm,x in(('只有台指',(m2,w2.sum()**-.5)),):
    for fn,fm,fe in(('美股 3 個（台股季線上）',.035,.022),('8 個指數（台股季線上）',.026,.020),('8 個指數（全部）',.039,.016)):
        ww=np.array([1/x[1]**2,1/fe**2]); print('   再加上',fn,'→',round((ww@np.array([x[0],fm]))/ww.sum(),3),'±',round(ww.sum()**-.5,3))
