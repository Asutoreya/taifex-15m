"""40 萬全放台灣：最差幾段連續 2～3 天，各種部位會不會追繳／斷頭、停損實際出在哪。"""
import csv, collections, numpy as np
by=collections.defaultdict(dict)
for r in csv.DictReader(open('/tmp/fmx/fm_tx_daily.csv')):
    if r['trading_session']!='position' or 'W' in r['contract_date'] or '/' in r['contract_date']: continue
    if float(r['volume'] or 0)<=0: continue
    by[r['date']][r['contract_date']]=tuple(float(r[k]) for k in ('open','max','min','close','volume'))
DS=sorted(by)
def seq(d0,n):
    i=DS.index(d0); c=min(by[DS[i+1]]); c0=by[d0][c][3]
    return [(DS[j],)+tuple(x/c0-1 for x in by[DS[j]][c][:4])+(by[DS[j]][c][1]==by[DS[j]][c][2],) for j in range(i+1,i+1+n)]
P=38757.; MO,MM=35050.,26900.; E=4e5
def pos(lev):
    q=np.floor(E*lev/(P*10)+1e-9); r=(E*lev-q*P*10)/2; r=min(r,.9*E-q*P*10*.1); r=round(r/1000)*1000 if r>=1e4 else 0.
    return q,r
def sim(sq,q,e2,dirn,stop):
    """dirn=+1 多、−1 空；stop＝停損距離（%）；回傳 (不出場的保證金狀態, 依停損實際出場的帳戶損益)"""
    fut=E-e2; worst=''; g=1.; ex=None; etf=e2
    for d,o,h,l,c,lock in sq:
        adv=l if dirn>0 else h; low=fut+dirn*q*10*P*adv; cl=fut+dirn*q*10*P*c
        if not worst:
            if low<.25*q*MO: worst=f'{d} 盤中斷頭（權益 {low/1e4:.1f} 萬）'
            elif cl<q*MM: worst=f'{d} 收盤追繳（權益 {cl/1e4:.1f} 萬 < 維持 {q*MM/1e4:.1f} 萬）'
        if ex is None and not lock:
            if dirn*o<=-stop: ex=(d,o)
            elif dirn*adv<=-stop: ex=(d,-dirn*stop)
    if ex is None: ex=(sq[-1][0],sq[-1][4])
    # 00631L：每天 2 倍（用台指日報酬近似），在出場那天開盤／停損價一起賣
    v=1.; prev=0.
    for d,o,h,l,c,lock in sq:
        px=ex[1] if d==ex[0] else c
        v*=1+2*((1+px)/(1+prev)-1); prev=c
        if d==ex[0]: break
    pnl=dirn*q*10*P*ex[1]+e2*(v-1)
    return worst or '不追繳', ex, pnl/E*100
S=[('2025/4 關稅：4/7 跌停鎖死、3 天 −19.6%','2025-04-02',3,+1),('2024/8 日圓套利平倉：2 天 −14.5%','2024-08-01',3,+1),
   ('2004/3 319 槍擊：跌停鎖死、2 天 −13.5%','2004-03-19',2,+1),('2026/11/6 單日盤中 −10.1%','2026-11-05',1,+1),
   ('2025/4/10 漲停鎖死、隔天再漲','2025-04-09',2,-1),('2026/11/24 漲停 +10.2%','2026-11-23',2,-1),('2009/4/30 起 3 天 +19.5%（7% 漲跌幅時代）','2009-04-29',3,-1)]
CASE=[('多單全倉上限 2.5 倍',+1,2.5,.06),('多單 VIX 加大上限 3.75 倍',+1,3.75,.06),('今天的全倉 1.68 倍',+1,1.68,2*1730.3/P),('今天的加大 2.52 倍',+1,2.52,2*1730.3/P),
      ('放空 ×1.25 上限 3.125 倍',-1,3.125,.06),('今天的放空 2.10 倍',-1,2.10,2*1730.3/P)]
for lab,d0,n,dirn in S:
    sq=seq(d0,n); print('\n'+lab+'：'+'，'.join(f"{d[5:]} 開{o:+.1%} 低{l:+.1%} 高{h:+.1%} 收{c:+.1%}{'（鎖死）' if k else ''}" for d,o,h,l,c,k in sq))
    for cl,dd,lev,stp in CASE:
        if dd!=dirn: continue
        q,e2=pos(lev)
        if dirn<0: e2=0.   # 放空不買正2
        w,ex,p=sim(sq,q,e2,dirn,stp)
        print(f"   {cl}：微台 {q:.0f} 口＋正2 {e2/1e4:.1f} 萬（期貨戶 {(E-e2)/1e4:.1f} 萬，維持 {q*MM/1e4:.1f} 萬）｜都不出場：{w}｜照停損（{stp:.1%}）{ex[0][5:]} 在 {ex[1]:+.1%} 出場，帳戶 {p:+.1f}%")
