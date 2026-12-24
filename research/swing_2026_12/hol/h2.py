"""規則的多單、放空：依「買進當天是星期幾」「買進後第一個隔夜是平日／週末／連假」「訊號日到買進日之間有沒有連假」分組。
真的訊號（2015/6～2026/12）、81 組鄰近參數、假訊號（2000～2026，200 份）。"""
from cal import *
import pickle
TT=[b for b in T2 if b['d']<=END]; Dt=[b['d'] for b in TT]; It={d:i for i,d in enumerate(Dt)}
INF={}
def info(d,D,I):
    i=I[d]; a=between(D[i-1],D[i]); b=between(D[i],D[i+1]) if i+1<len(D) else (1,1,False,1); return dict(wd=DT(d).weekday(),gp=a[0],np=a[1],gn=b[0],nn=b[1],en=b[2],xn=b[3])
def trades(R_,D,I,kind,start):
    L=R_['txL'][1] if kind=='L' else [r for r in R_['runs'] if r['exitDate']]; out=[]
    for t in L:
        if t['entryDate'] in I and I[t['entryDate']]>0:
            f=info(t['entryDate'],D,I); 
            # 抱單期間跨過幾個週末、幾個 ≥4 天的連假
            i,j=I[t['entryDate']],I[t['exitDate']]; gs=[ (DT(D[k])-DT(D[k-1])).days for k in range(i+1,j+1)]; f.update(d=t['entryDate'],x=t['exitDate'],n=j-i,R=t.get('wR',None) if kind=='L' else (t['entry']-t['exit'])/t['entry']*100,pct=t.get('pct'),stop='停損' in (t['why'] or ''),wk=sum(g==3 for g in gs),lg=sum(g>=4 for g in gs)); out.append(f)
    return out
def summ(lab,T,m,key='R'):
    v=np.array([t[key] for t in T if m(t)],float)
    if len(v)<3: print('   %-26s %3d筆'%(lab,len(v))); return
    s=np.array([t['stop'] for t in T if m(t)]); print('   %-26s %5d筆 平均%+.2f 中位%+.2f 勝率%3.0f%% 停損%3.0f%% 標準差%.2f t%4.1f'%(lab,len(v),v.mean(),np.median(v),100*(v>0).mean(),100*s.mean(),v.std(),t_(v)))
def show(nm,T):
    print('\n==',nm,len(T),'筆')
    for w in range(5): summ('週'+'一二三四五'[w]+'買',T,lambda t:t['wd']==w)
    summ('買完隔天就開',T,lambda t:t['gn']==1); summ('買完是一般週末',T,lambda t:t['gn']==3 and t['xn']==1); summ('買完是 2～3 天假(平日)',T,lambda t:t['gn'] in(2,3) and t['xn']>1); summ('買完是 ≥4 天連假',T,lambda t:t['gn']>=4)
    summ('買完美股休市(n=0)',T,lambda t:t['nn']==0); summ('買完美股多開(n≥2)',T,lambda t:t['nn']>=2); summ('買完美股提早收',T,lambda t:t['en'])
    summ('訊號到買進隔週末',T,lambda t:t['gp']==3); summ('訊號到買進隔 ≥4 天',T,lambda t:t['gp']>=4); summ('訊號到買進美股休市',T,lambda t:t['np']==0)
    summ('抱單有跨 ≥4 天連假',T,lambda t:t['lg']>0); summ('抱單沒跨連假',T,lambda t:t['lg']==0)
if __name__=='__main__':
    real={'L':[],'S':[]}; nb={'L':[],'S':[]}
    for seg in ('old','new'):
        z=(ZTL,{},FL,DAYL,O0,O1) if seg=='old' else (ZT,ZO,FL,DAY1,S0,END); tx=[b for b in T2 if b['d']<=z[5]]; R_=HL.run(tx,z[0],z[1],z[2],z[3],z[4])
        for k in 'LS': real[k]+=trades(R_,Dt,It,k,z[4])
        for p in NB:
            q=zz(p); R_=HL.run(tx,q[0],q[1] if seg=='new' else {},z[2],z[3],z[4])
            for k in 'LS': nb[k]+=trades(R_,Dt,It,k,z[4])
    show('台指多單（真的訊號，R＝全倉停損一次）',real['L']); show('外資轉空後放空（真的訊號，%）',real['S']); show('台指多單 × 81 組鄰近參數',nb['L']); show('放空 × 81 組',nb['S'])
    pickle.dump(dict(real=real,nb=nb),open(CA+'_h2.pkl','wb'))
    # 假訊號 2000～2026
    CALz=[d for d in sorted(ZT) if d>=S0]; fk={'L':[],'S':[]}
    for seed in range(200):
        rng=np.random.default_rng(seed); pick=[]
        while len(pick)<len(FN): s=rng.integers(0,len(CALz)-40); pick+=CALz[s:s+40]
        m=dict(zip(FN,pick)); g=lambda Z:{d:Z[q] for d,q in m.items() if q in Z}; R_=HL.run(TXS,g(ZT),g(ZO),FLL,g(DAY1),'2000-01-04')
        for k in 'LS': fk[k]+=trades(R_,D_,IX,k,'2000-01-04')
    show('假訊號多單（2000～2026，200 份）',fk['L']); show('假訊號放空',fk['S']); pickle.dump(fk,open(CA+'_h2f.pkl','wb'))
