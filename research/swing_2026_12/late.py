"""錯過訊號、晚 k 天才進（原單還在場）：平均 R；等跌回進場價以下才進。"""
from live_backtest import *
R_,tx,sx=rules(end='2026-12-17'); t=R_['txL'][1]; ix={b['d']:i for i,b in enumerate(tx)}
def one(x,j):
    e=tx[j]['o']; a=tx[j-1]['atr']; st0=e-2*a; ext=e; z=ix[x['exitDate']]; sig='停損' not in x['why']
    for i in range(j,len(tx)):
        b=tx[i]
        if sig and i==z: return (b['o']-e)/(2*a)
        if b['l']<=st0: return (min(st0,b['o'])-e)/(2*a)
        ext=max(ext,b['h']); st0=max(st0,ext-3*b['atr'])
        if ZT.get(b['d'],0)<=-1.5 and i+1<len(tx): return (tx[i+1]['o']-e)/(2*a)
    return None
for k in (0,1,2,3,5,8,10):
    r=[one(x,ix[x['entryDate']]+k) for x in t if ix[x['entryDate']]+k<ix[x['exitDate']]]; r=[q for q in r if q is not None]; print(k,len(r),round(np.mean(r),2),round(np.mean(np.array(r)>0),2))
w=[];miss=[]
for x in t:
    i0=ix[x['entryDate']]; z=ix[x['exitDate']]; j=next((j for j in range(i0+1,z) if tx[j-1]['c']<x['entry']),None)
    (w.append(one(x,j)) if j else miss.append(x['R']))
print('等跌回',len(w),np.mean([q for q in w if q is not None]).round(2),'錯過',len(miss),'錯過的平均R',np.mean(miss).round(2))
