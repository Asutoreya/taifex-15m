import sys,csv; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/ver/s3')
from q1b import *
P={p['晚上']:p for p in csv.DictReader(open(S+'prop/trades_night50.csv'))}; k,j,l=QM.index(30),EM.index(30),SL.index(.75)
def mk(g): return {t['ev']:(t,t['R'][j,0 if t['qo'][k]>0 else 1,l]) for t in T if t['us'] and t['gap']==1 and t['cat']=='0050' and abs(t['qo'][k])>.15 and np.isfinite(t[g]) and t[g]*t['qo'][k]>0}
A=mk('Gadj'); B=mk('G'); print('照調整後近月：',len(A),'和清單一樣',set(A)==set(P),'損益差最大',max(abs(A[e][1]-float(P[e]['淨損益ATR'])) for e in P).__round__(4))
print('照規格文字（次月收盤）：',len(B),'多出',[(e,round(B[e][0]['G'],3),round(B[e][0]['Gadj'],3),round(B[e][1],3)) for e in B if e not in A],'少掉',[(e,round(A[e][0]['G'],3),round(A[e][1],3)) for e in A if e not in B])
z=[t for t in T if t['cat']=='0050' and t['gap']==1]; print('抱 0050 的晚上，台指在季線上的比例',round(np.mean([t['up60'] for t in z]),3),len(z)); z=[t for t in T if t['cat']=='空手' and t['gap']==1]; print('空手的晚上 在季線上',round(np.mean([t['up60'] for t in z]),3))
E2=[t for t in T if t['how']!='同合約']; d=[t['G']-t['Gadj'] for t in E2 if np.isfinite(t['G'])]; print('結算日 G 兩種算法差（ATR）中位',round(np.median(np.abs(d)),3),'最大',round(np.max(np.abs(d)),2),'正負號會變的晚上',sum(t['G']*t['Gadj']<0 for t in E2),'/',len(E2))
# 線上／線下：夜盤動能（不分同向）台指＋美股三指數
import fxa
f=lambda c:np.array([t['R'][j,0 if t['qo'][k]>0 else 1,l] for t in T if t['us'] and t['gap']==1 and abs(t['qo'][k])>.15 and c(t)])
for nm,c in(('線上',lambda t:t['up60']),('線下',lambda t:not t['up60'])): print('台指 不分同向 季線',nm,st(f(c)))
a,b=f(lambda t:not t['up60']),f(lambda t:t['up60']); t1=(a.mean()-b.mean())/(a.var(ddof=1)/len(a)+b.var(ddof=1)/len(b))**.5
n1=lambda z,w:z['gc']==1; X=fxa.get(fxa.US,'clk',f=lambda z,w:n1(z,w)&~z['tw']); Y=fxa.get(fxa.US,'clk',f=lambda z,w:n1(z,w)&z['tw']); sx,sy=fxa.bs(X)[3],fxa.bs(Y)[3]; t2=(X[:,0].mean()-Y[:,0].mean())/(sx**2+sy**2)**.5; print('線下−線上：台指',round(a.mean()-b.mean(),3),'t',round(t1,2),'；美股三指數',round(X[:,0].mean()-Y[:,0].mean(),3),'t',round(t2,2),'；合併 t',round((t1+t2)/2**.5,2))
