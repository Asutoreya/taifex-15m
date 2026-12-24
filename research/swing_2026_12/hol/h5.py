"""A) 規則真的抱著期貨跨過 ≥4 天連假的每一次：開盤跳空、對帳戶的影響。B) 再試幾種比較細的做法。C) 費半那條規則。"""
from h3 import *
def runs_():
    out=[]
    for seg in ('old','new'):
        z=(ZTL,{},FL,DAYL,O0,O1) if seg=='old' else (ZT,ZO,FL,DAY1,S0,END); tx=[b for b in T2 if b['d']<=z[5]]; out.append((seg,tx,HL.run(tx,z[0],z[1],z[2],z[3],z[4]),z[4]))
    return out
def exposure(tx,R_,st0,lo=4):
    """每次跨過 ≥lo 天：日期、天數、方向、槓桿（用淨值算）、開盤跳空％、對帳戶％。"""
    longs={t['entryDate']:t for t in R_['txL'][1]+([R_['txL'][0]] if R_['txL'][0] else [])}; shorts={r['entryDate']:r for r in R_['runs']}; base=heq(tx,R_,ES,st0); g,n=gn(tx); out=[]
    for i in range(1,len(tx)):
        if g[i]<lo or tx[i]['d']<st0: continue
        e=[]
        heq(tx,R_,ES,st0,hold=lambda k:(e.append(k) or 1.) if False else 1.)
        a=heq(tx[:i+1],R_,None,st0); b=heq(tx[:i+1],R_,None,st0,hold=lambda k:0. if k==i else 1.)
        # 對帳戶影響 = 有抱 vs 沒抱（不含成本）
        d=tx[i]['d']; L=next((t for t in longs.values() if t['entryDate']<d<=(t.get('exitDate') or '9999')),None); H=next((r for r in shorts.values() if r['entryDate']<d<=(r.get('exitDate') or '9999')),None)
        if not L and not H: continue
        gap=(tx[i]['o']/tx[i-1]['c']-1)*100; out.append((tx[i-1]['d'],d,int(g[i]),int(n[i]),'多' if L else '空',gap,(tx[i]['o']-tx[i-1]['c'])/tx[i-1]['atr']))
    return out
def lev_at(tx,R_,st0):
    """每天開盤前（前一天收盤後）期貨的實際槓桿（帶正負號）。"""
    out={}; longs={t['entryDate']:t for t in R_['txL'][1]+([R_['txL'][0]] if R_['txL'][0] else [])}
    # 用「隔夜多賺 1%」的差反推：直接在 heq 裡記
    return out
def heq_pos(tx,R_,st0):
    """回傳 {日期: 前一晚抱著的 (u−v)×昨收÷淨值}。"""
    txL,runs=R_['txL'],R_['runs']; longs={t['entryDate']:t for t in txL[1]+([txL[0]] if txL[0] else [])}; shorts={r['entryDate']:r for r in runs}; eq,u,v,L,H,out=1.,0.,0.,None,None,{}
    for i in range(1,len(tx)):
        b,p=tx[i],tx[i-1]; d,o_,pc=b['d'],b['o'],p['c']
        if d<st0: continue
        out[d]=(u-v)*pc/eq
        if H and H.get('exitDate')==d and H.get('why')=='夜盤緊急停損': eq-=v*(H['exit']-pc); H,v=None,0.
        eq+=(u-v)*(o_-pc)
        if L and L.get('exitDate')==d and '停損' not in L.get('why',''): L,u=None,0.
        if H and H.get('exitDate')==d and '停損' not in (H.get('why') or ''): H,v=None,0.
        if not L and d in longs: L=longs[d]; u=eq*swing.size_lev(swing.lev_cap(o_,p['atr']),L.get('size',1.))/o_
        if L:
            for a in L.get('adds',[]):
                if a['date']==d: u=max(u,eq*a['to']/a['px'])
        if not H and d in shorts and p['atr']: H=shorts[d]; v=eq*swing.lev_cap(o_,p['atr'])*S.POST_K/o_
        if L and L.get('exitDate')==d: eq+=u*(L['exit']-o_); L,u=None,0.
        if H and H.get('exitDate')==d and '停損' in (H.get('why') or ''): eq-=v*(H['exit']-o_); H,v=None,0.
        eq+=(u-v)*(b['c']-o_)
    return out
if __name__=='__main__':
    al=[]
    for seg,tx,R_,st0 in runs_():
        P=heq_pos(tx,R_,st0); g,n=gn(tx)
        for i in range(1,len(tx)):
            d=tx[i]['d']
            if d in P and abs(P[d])>1e-9: al.append((d,int(g[i]),int(n[i]),P[d],(tx[i]['o']/tx[i-1]['c']-1)*100,tx[i-1]['d'],(tx[i]['o']-tx[i-1]['c'])/tx[i-1]['atr']))
    print('規則抱著期貨過夜的晚上',len(al))
    for lab,f in (('隔天照開',lambda a:a[1]==1),('一般週末',lambda a:a[1]==3),('≥4 天連假',lambda a:a[1]>=4),('≥6 天長假',lambda a:a[1]>=6),('美股休市',lambda a:a[2]==0),('台股休、美股開≥2場',lambda a:a[2]>=2)):
        v=np.array([a[3]*a[4] for a in al if f(a)]); print('  %-14s %4d次 對帳戶 平均%+.2f%% 標準差%.2f 最好%+.1f%% 最差%+.1f%% 賠超過5%%的 %d 次（%.1f%%）合計%+.1f%%'%(lab,len(v),v.mean(),v.std(),v.max(),v.min(),(v<-5).sum(),100*(v<-5).mean(),v.sum()))
    print('\n抱著部位跨過 ≥4 天連假：'); 
    for a in al:
        if a[1]>=4: print('  %s→%s %2d天 美股%d場 槓桿%+.2f 開盤%+.2f%%（%+.1fATR）→ 帳戶%+.1f%%'%(a[5],a[0],a[1],a[2],a[3],a[4],a[6],a[3]*a[4]))
    # 最大的一般隔夜虧損
    print('\n帳戶隔夜最傷的 12 次：')
    for a in sorted(al,key=lambda a:a[3]*a[4])[:12]: print('  %s→%s 隔%d天 美股%d場 槓桿%+.2f 開盤%+.2f%% → 帳戶%+.1f%%'%(a[5],a[0],a[1],a[2],a[3],a[4],a[3]*a[4]))
