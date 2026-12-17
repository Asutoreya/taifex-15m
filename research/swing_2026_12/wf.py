from tests import *
print('\n===== 小空間（只有 補槓桿 × 0050，其他照現行）')
sub=[i for i,x in enumerate(names) if x[2:]==BASE[2:]]; Rs=R[sub]; ns=[names[i] for i in sub]
import tests as TT
TT.ib=ns.index(BASE); TT.ip=ns.index(PK)
for S in(10,16):
    r=cscv(Rs,S,'sh'); print(len(sub),'組 S',S,'PBO',round(r['pbo'],3),'挑最好輸現行',round(r['lose'],3),'另一半',round(r['oos'],3),round(r['base'],3),round(r['pk'],3),'建議輸現行',round(r['pk_lose'],3))
    print(Counter(ns[i][:2] for i in r['sel']).most_common(5))
print('\n===== Walk-forward（每年初只用以前的資料挑，下一年照做）')
def dd(z): e=np.cumprod(np.append(1,1+z)); return (e/np.maximum.accumulate(e)-1).min()*100
def wfw(R,names,win,crit,start,step='Y',verbose=False):
    ym=np.array([s[:4] for s in DT]) if step=='Y' else np.array([s[:4]+('H1' if s[5:7]<='06' else 'H2') for s in DT])
    ps=[p for p in sorted(set(ym)) if p>=start]; out=[]; pick=[]; loc=[]
    for p in ps:
        a=np.argmax(ym==p); tr=slice(max(0,a-win) if win else 0,a); X=R[:,tr].astype(np.float64)
        if crit=='sh': s=X.mean(1)/X.std(1)
        elif crit=='log': s=np.log1p(X).sum(1)
        elif crit=='mar':
            e=np.cumprod(1+X,1); pk=np.maximum.accumulate(np.maximum(e,1),1); d=(e/pk-1).min(1); s=(e[:,-1]**(252/X.shape[1])-1)/-np.minimum(d,-.05)
        elif crit=='plat':   # 平原：每個旋鈕值的平均名次，取每個旋鈕最好的值
            s0=X.mean(1)/X.std(1); Nm=np.array(names,dtype=object); best=tuple(max(dict.fromkeys(Nm[:,c]),key=lambda v:s0[Nm[:,c]==v].mean()) for c in range(Nm.shape[1])); s=np.zeros(len(names)); s[names.index(best)]=1
        i=int(np.argmax(s)); pick.append(names[i]); out.append(R[i][ym==p])
    return np.concatenate(out).astype(float),pick,ym>=start
for nm,RR,NN in(('完整 38,880 組',R,names),('小空間 135 組',Rs,ns)):
    for start in('2021','2022'):
        for win,wl in((0,'之前全部'),(756,'過去3年')):
            for crit,cl in(('sh','Sharpe'),('mar','年化÷回檔'),('log','報酬'),('plat','各旋鈕平均最好')):
                x,pk,m=wfw(RR,NN,win,crit,start); b=R[ib][m].astype(float); g=R[ip][m].astype(float)
                ann=lambda z:(np.prod(1+z)**(252/len(z))-1)*100
                print(f'{nm} {start}起 {wl} {cl}: 重挑 年化{ann(x):.0f}% Sh{sr(x):.2f} DD{dd(x):.1f} ｜現行 {ann(b):.0f}% {sr(b):.2f} {dd(b):.1f} ｜建議 {ann(g):.0f}% {sr(g):.2f} {dd(g):.1f}')
        if start=='2021': print('   每年挑到：',[p[:2] if nm[0]=='小' else p for p in pk])
