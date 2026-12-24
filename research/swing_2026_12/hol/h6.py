"""比較細的做法，只動「新單」：假前一天進場先半倉、還沒賺的單遇 ≥4 天連假先減半、連假後第一天延一天進場。真的訊號、81 組、假訊號。"""
from h3 import *
def heq2(tx,R_,es,start,rule=None):
    """rule：None／'newhalf'（買進隔天起是 ≥4 天連假 → 那個隔夜只留一半）／'lossflat'／'losshalf'（收盤還在成本以下的單跨 ≥4 天連假 → 出清／減半）／'late'（連假後第一天的進場延一天）／'late6'。"""
    g,n=gn(tx); txL,runs=R_['txL'],R_['runs']; ds=[b['d'] for b in tx]; ix={d:i for i,d in enumerate(ds)}
    T=[(t['entryDate'],t.get('exitDate') or '9999',t['entry'],1) for t in txL[1]+([txL[0]] if txL[0] else [])]+[(r['entryDate'],r.get('exitDate') or '9999',r['entry'],-1) for r in runs]
    k=np.ones(len(tx)+1); dl=set()
    for a,x,e,s in T:
        i=ix[a]
        if rule in('late','late6') and g[i]>=(4 if rule=='late' else 6): dl.add(i)
        if rule=='newhalf' and g[i+1]>=4: k[i+1]=.5
        if rule in('losshalf','lossflat'):
            j=i
            while j+1<len(tx) and ds[j]<x:
                if g[j+1]>=4 and s*(tx[j]['c']-e)<0: k[j+1]=.5 if rule=='losshalf' else 0.
                j+=1
    return heq(tx,R_,es,start,hold=(lambda i:k[i]) if rule and rule[:4]!='late' else None,dele=(lambda i:i in dl) if rule and rule[:4]=='late' else None)
RL=(None,'newhalf','losshalf','lossflat','late','late6'); NM={None:'照規則','newhalf':'假前一天買的先半倉過假','losshalf':'還沒賺的單過假減半','lossflat':'還沒賺的單過假出清','late':'連假後第一天不買、延一天','late6':'≥6天長假後延一天'}
def one(a):
    seg,p=a
    if seg=='fake':
        rng=np.random.default_rng(p); CALz=[d for d in sorted(ZT) if d>=S0]; pick=[]
        while len(pick)<len(FN): s=rng.integers(0,len(CALz)-40); pick+=CALz[s:s+40]
        m=dict(zip(FN,pick)); g=lambda Z:{d:Z[q] for d,q in m.items() if q in Z}; tx,es,st0=TXS,ESL,'2000-01-04'; R_=HL.run(tx,g(ZT),g(ZO),FLL,g(DAY1),st0)
    else:
        q=(ZT,ZO) if p is None else zz(p); z=(DAYL,O0,O1) if seg=='old' else (DAY1,S0,END); tx=[b for b in T2 if b['d']<=z[2]]; es=ES; st0=z[1]; R_=HL.run(tx,(ZTL if p is None else q[0]) if seg=='old' else q[0],{} if seg=='old' else q[1],FL,z[0],st0)
    return seg,p,{k:met(heq2(tx,R_,es,st0,k)) for k in RL}
if __name__=='__main__':
    J=[('new',None),('old',None)]+[('new',p) for p in NB]+[('old',p) for p in NB]+[('fake',s) for s in range(100)]
    with Pool(2) as P: res=P.map(one,J,chunksize=4)
    pickle.dump(res,open(CA+'_h6.pkl','wb'))
    for seg,nm in (('new','真的訊號 2018/8～2026/12'),('old','真的訊號 2015/6～2018/8')):
        r=next(x for x in res if x[0]==seg and x[1] is None)[2]; Q=[x[2] for x in res if x[0]==seg and x[1] is not None]; print('\n',nm)
        for k in RL: a=np.array([q[k] for q in Q]); b=np.array([q[None] for q in Q]); print('  %-14s 年化%6.1f%% 回檔%6.1f%% 夏普%.2f ｜81組 年化中位%5.1f 回檔中位%6.1f 最差5%%%6.1f 夏普中位%.2f ｜比照規則好：夏普%3.0f%% 回檔%3.0f%%'%((NM[k],)+r[k]+(np.median(a[:,0]),np.median(a[:,1]),np.percentile(a[:,1],5),np.median(a[:,2]),100*(a[:,2]>b[:,2]+1e-9).mean(),100*(a[:,1]>b[:,1]+1e-9).mean())))
    Q=[x[2] for x in res if x[0]=='fake']; b=np.array([q[None] for q in Q]); print('\n 假訊號 2000～2026（100 份）')
    for k in RL: a=np.array([q[k] for q in Q]); print('  %-14s 平均差：年化%+.2f 回檔%+.2f 夏普%+.3f ｜夏普較好%3.0f%% 回檔較淺%3.0f%%'%(NM[k],*(a-b).mean(0),100*(a[:,2]>b[:,2]+1e-9).mean(),100*(a[:,1]>b[:,1]+1e-9).mean()))
