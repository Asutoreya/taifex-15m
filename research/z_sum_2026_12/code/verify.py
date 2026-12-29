"""獨立核對：只用原始 CSV 和標準函式庫，不用任何專案程式。重算 z、總和、被擋的 0050 日子、加大後的報酬、事件報酬。"""
import csv,sys,statistics as st
R=sys.argv[1]
def rows(p): return list(csv.DictReader(open(R+p,encoding='utf-8')))
def z(net):
    D=sorted(net); v=[net[d] for d in D]; o={}
    for i in range(5,len(D)):
        w=[v[k]-v[k-5] for k in range(max(5,i-60),i)]
        if len(w)>=40 and st.pstdev(w): o[D[i]]=round((v[i]-v[i-5])/st.pstdev(w),2)
    return o
f=z({r['date']:float(r['net']) for r in rows('data/foreign.csv')}); g=z({r['date']:float(r['net']) for r in rows('data/opt_foreign.csv')})
P={}
for p in('data/hist/tx_1d.csv','data/tx_1d.csv'):
    for r in rows(p): P[r['time']]=[float(r[k]) for k in('open','high','low','close')]
D=sorted(P); I={d:i for i,d in enumerate(D)}
def s(x,d,n):
    i=I[d]; q=[x.get(k) for k in D[i-n+1:i+1]]; return None if None in q else sum(q)
T=[d for d in D if '2018-08-20'<=d]
for n,th in((1,1.5),(5,5),(8,6)):
    for sg in(1,-1):
        H=[d for d in T if s(f,d,n) is not None and s(f,d,n)*sg>=th]; ev=[d for k,d in enumerate(H) if k==0 or I[d]-I[H[k-1]]>5]; out=[]
        for k in(5,10,20):
            r=[(P[D[I[d]+1+k]][0]/P[D[I[d]+1]][0]-1)*100 for d in ev if I[d]+1+k<len(D)]; out.append(f'{k}天 {st.mean(r):+.2f}%（{sum(x*sg>0 for x in r)/len(r):.0%}）')
        print(f'{n} 天總和 {"≥+" if sg>0 else "≤−"}{th}: {len(ev)} 次',' '.join(out))
print('平常',' '.join(f'{k}天 {st.mean([(P[D[I[d]+1+k]][0]/P[D[I[d]+1]][0]-1)*100 for d in T if I[d]+1+k<len(D)]):+.2f}%' for k in(5,10,20)))
# 0050 在季線上的日子（不管手上有沒有台指）：隔天開盤→隔天收盤＋再隔天開盤前，依 6 天兩個 z 總和分組
E={}
for r in rows('data/research/0050_1d.csv'): E[r['date']]=(float(r['open'])*float(r['adjclose'])/float(r['close']),float(r['adjclose']))
ED=sorted(E); a=[];b=[]
for i in range(60,len(ED)-2):
    d=ED[i]
    if d<'2018-08-20' or d not in I: continue
    if E[d][1]<=st.mean(E[k][1] for k in ED[i-59:i+1]): continue
    x,y=s(f,d,6),s(g,d,6)
    if x is None or y is None: continue
    (a if x+y<=-6 else b).append((E[ED[i+2]][0]/E[ED[i+1]][0]-1)*100)
print(f'0050 季線上、隔天開盤買抱一天：6 天兩個 z 總和 ≤−6 的 {len(a)} 天平均 {st.mean(a):+.3f}%，其他 {len(b)} 天 {st.mean(b):+.3f}%（到 {ED[-1]}）')
