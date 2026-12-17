"""美國帳戶（USD＋空手抱 EWT）與台指做空 2011 起，用同一份線上規則。"""
from live_backtest import *
def us(R_,sx,tx,volw=False,sw=1.,fx=True,start='2018-08-09',cost=.0005,lev=2.,tool='USD'):
    L_=R_['soxL'][1]+([dict(R_['soxL'][0],exitDate=None,exit=None,why='')] if R_['soxL'][0] else [])
    ent={t['entryDate']:t for t in L_}; S.LIVE_START=start
    path=dict(S.sleeve_path(ES,[(R_['soxL'][0],R_['soxL'][1])],tx if volw else None)) if sw else {}
    # 0050 當天收盤決定 → 當晚美股開盤買賣 EWT：用「前一個台股收盤」的權重，日期對到美股日
    pd_=sorted(path); D_=[b['d'] for b in sx]; s=bisect.bisect_left(D_,start); eq=1.; hold=False; cur=None; hw=0.; out=[]; pu=pe=None
    es_={x['d']:x for x in ES}; ed=sorted(es_)
    held=0.
    for i in range(s,len(sx)):
        b=sx[i]; d=b['d']; u=USD.get(d); w_=EWT.get(d); p=sx[i-1]; up=USD.get(p['d']); ep=EWT.get(p['d'])
        if hold: eq*=(u[0]/up[1]) if u and up else 1+2*(b['o']/p['c']-1)
        if cur and cur['exitDate']==d and '停損' not in cur['why']: eq*=1-cost; hold=False; cur=None
        # EWT 隔夜
        if hw and w_ and pe: eq*=1+hw*(w_[0]/pe-1); pe=w_[0]
        k=bisect.bisect_right(ed,d)-1; x=es_[ed[k]]    # 同一天台股已收盤
        busy=cur is not None or d in ent
        w=(S.etf_weight(tx,x['d']) if volw else 1.)*sw if x['above'] and not busy else 0.
        if w==0 or hw==0 or abs(w-hw)>.2*hw:
            if w!=hw: eq*=1-abs(w-hw)*cost; hw=w; pe=w_[0] if w_ else pe
        if d in ent: cur=ent[d]; hold=True; eq*=1-cost
        if cur and cur['exitDate']==d:
            eq*=1+2*(cur['exit']/b['o']-1); eq*=1-cost; hold=False; cur=None
        elif hold: eq*=(u[1]/u[0]) if u else 1+2*(b['c']/b['o']-1)
        if hw and w_: eq*=1+hw*(w_[1]/pe-1); pe=w_[1]
        f=1.
        if fx:
            ks=bisect.bisect_right(FK,d)-1; f=FX[FK[ks]][1]
        out.append((d,eq*f))
    f0=out[0][1] if fx else 1.; g0=FX[FK[bisect.bisect_right(FK,D_[s-1])-1]][1] if fx else 1.
    return [(a,v/g0) for a,v in out]
FK=sorted(FX)
if __name__=='__main__':
    R_,tx,sx=rules(end='2026-12-10'); t=R_['soxL'][1]; print('費半筆數',len(t),'勝率',np.mean([x['R']>0 for x in t]).round(3),'平均R',np.mean([x['R'] for x in t]).round(3),'持有',R_['soxL'][0] and R_['soxL'][0]['entryDate'])
    for nm,kw in(('只做費半（空手現金）',dict(sw=0)),('＋空手 EWT 滿倉',{}),('＋空手 EWT 依波動',dict(volw=True))):
        line('換回台幣 '+nm,us(R_,sx,tx,**kw)); line('美元計 '+nm,us(R_,sx,tx,fx=False,**kw))
    bh=[(d,USD[d][1]/USD['2018-08-08'][1]) for d in [b['d'] for b in sx] if d>='2018-08-09' and d in USD]; line('USD 買了不動（美元）',bh)
    # 累積 R 的回檔、連虧
    def track(ts,key='wR'):
        c=pk=dd=0.; k=m=0
        for x in ts:
            c+=x[key]; pk=max(pk,c); dd=min(dd,c-pk); k=k+1 if x['R']<0 else 0; m=max(m,k)
        return dict(n=len(ts),sumR=round(c,1),avg=round(c/len(ts),3),dd=round(dd,2),streak=m,win=round(np.mean([x['R']>0 for x in ts])*100,1))
    print('費半',track(t)); R2,tx2,sx2=rules(end='2026-12-15'); a=R2['txL'][1]; print('台指多（新規則 wR）',track(a),'每年',round(len(a)/8.35,1)); print('  舊算法 R×size',round(sum(x['R']*x['size'] for x in a)/len(a),3))
    R3,tx3,_=rules(start='2011-06-01',end='2026-12-15',ZT={d:z for d,z in ZT.items()}); z=R3['txS'][1]; print('散戶空 2011 起（有台指多單就不做）',track(z)); 
    for x in z: print('  ',x['entryDate'],x['exitDate'],x['pct'],x['R'],x['why'])
    ps=R2['runs']; r=[(p['entry']-p['exit'])/p['entry']*100 for p in ps]; print('放空2天',len(r),'勝率',np.mean(np.array(r)>0).round(3),'平均%',np.mean(r).round(2),'最差',min(r),'最好',max(r))
    ad=[(x['entryDate'],q) for x in a for q in x['adds']]; print(ad)
