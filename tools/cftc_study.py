"""研究：CFTC 交易者分類持倉報告（2010～）當美國版訊號，看那斯達克100／費半之後 5～20 日報酬、進出場規則與「平常持有＋訊號加碼」。資料 data/hist/cftc_tff.csv（tools/cftc_fetch.py）。"""
import csv, sys, bisect, statistics, random
from datetime import date, timedelta
H='/home/user/taifex-15m/data/hist/'
rows=list(csv.DictReader(open(H+'cftc_tff.csv')))
def load(p):
    r=list(csv.DictReader(open(p)))
    return [x['time'] for x in r],[float(x['open']) for x in r],[float(x['high']) for x in r],[float(x['low']) for x in r],[float(x['close']) for x in r]
def series(code):
    out={}
    for r in rows:
        if r['CFTC_Contract_Market_Code']!=code: continue
        try:
            raw=r['Report_Date_as_YYYY-MM-DD'].strip().split()[0]
            if '/' in raw:
                mm,dd_,yy=raw.split('/'); d=f"{int(yy):04d}-{int(mm):02d}-{int(dd_):02d}"
            else: d=raw[:10]
            out[d]={c:float(r[f'{c}_Positions_Long_All'] or 0)-float(r[f'{c}_Positions_Short_All'] or 0) for c in ('Dealer','Asset_Mgr','Lev_Money','NonRept')}
            out[d]['OI']=float(r['Open_Interest_All'] or 0)
        except ValueError: pass
    return out
def zs(S, cat, k=1, win=52):
    ds=sorted(S); v=[S[d][cat] for d in ds]; Z={}
    for i in range(k+win,len(ds)):
        ch=[v[j]-v[j-k] for j in range(i-win,i)]
        sd=statistics.pstdev(ch)
        if sd: Z[ds[i]]=(v[i]-v[i-k])/sd
    return Z
def release(d):  # 週二 → 週五公布 → 下個交易日（>週五）開盤
    y,m,dd=map(int,d.split('-')); return (date(y,m,dd)+timedelta(days=3)).isoformat()
def fwd_table(Z, px, label):
    D,O,Hh,L,C=px; n=len(D)
    res={}
    for d,z in Z.items():
        j=bisect.bisect_right(D,release(d))
        if j+20>=n: continue
        for h in (5,10,20):
            r=(C[j+h-1]/O[j]-1)*100
            b='z≥+1.5' if z>=1.5 else 'z≤−1.5' if z<=-1.5 else '中間'
            res.setdefault((h,b),[]).append(r); res.setdefault((h,'全部'),[]).append(r)
    s=f"{label:34s}"
    for h in (5,10,20):
        a=res.get((h,'全部'),[0]); hi=res.get((h,'z≥+1.5'),[]); lo=res.get((h,'z≤−1.5'),[])
        m=lambda x: f"{statistics.mean(x):+5.2f}%({len(x):3d})" if x else "   -   "
        s+=f" | {h:2d}日 全部{m(a)} 高{m(hi)} 低{m(lo)}"
    return s

if __name__=='__main__':

    mk={}
    for r in rows: mk.setdefault((r['CFTC_Contract_Market_Code'],r['Market_and_Exchange_Names']),0); mk[(r['CFTC_Contract_Market_Code'],r['Market_and_Exchange_Names'])]+=1
    for k,v in sorted(mk.items(),key=lambda x:-x[1])[:14]: print(v,k)
    NQp=load(H+'nq_1d.csv'); SOXp=load(H+'sox_1d.csv')
    for code,nm in (('20974+','那斯達克100'),('13874+','標普500')):
        S=series(code); print(f"\n== {nm} 持倉 {min(S)}～{max(S)} {len(S)}週 ==")
        for cat,cn in (('Lev_Money','槓桿基金'),('Asset_Mgr','資產管理'),('Dealer','交易商'),('NonRept','散戶(未申報)')):
            for k in (1,2,4):
                Z=zs(S,cat,k)
                for px,pn in ((NQp,'NQ'),(SOXp,'費半')):
                    print(fwd_table(Z,px,f"{cn} {k}週變化→{pn}"))

    
    NQp=load(H+'nq_1d.csv'); SOXp=load(H+'sox_1d.csv')
    def halves(Z,px,side_low=True,h=20):
        D,O,Hh,L,C=px; n=len(D); a=[];b=[];allr=[]
        for d,z in Z.items():
            j=bisect.bisect_right(D,release(d))
            if j+h>=n: continue
            r=(C[j+h-1]/O[j]-1)*100; allr.append((d,r))
            if (z<=-1.5 if side_low else z>=1.5): (a if d<'2018-07' else b).append(r)
        base1=statistics.mean([r for d,r in allr if d<'2018-07']); base2=statistics.mean([r for d,r in allr if d>='2018-07'])
        return f"前半(2010–2018/6) 訊號{statistics.mean(a):+.2f}%({len(a)}) vs 全部{base1:+.2f}% ｜ 後半 訊號{statistics.mean(b):+.2f}%({len(b)}) vs 全部{base2:+.2f}%"
    def rule(Z, px, lev=2, fee=0.0095, rt=0.001, enter_low=True, exit_opp=True, trail=3):
        D,O,Hh,L,C=px; n=len(D)
        ATR=[None]*n
        for i in range(20,n): ATR[i]=sum(max(Hh[k]-L[k],abs(Hh[k]-C[k-1]),abs(L[k]-C[k-1])) for k in range(i-19,i+1))/20
        ev={}
        for d,z in Z.items():
            j=bisect.bisect_right(D,release(d))
            if j<n: ev[j]=z
        start=min(ev); v=1; eq=[]; pos=None; nt=0; days=0
        for j in range(start,n):
            z=ev.get(j)
            ent = z is not None and (z<=-1.5 if enter_low else z>=1.5)
            ex = z is not None and (z>=1.5 if enter_low else z<=-1.5)
            if pos is None and ent and ATR[j-1]:
                pos={'e':O[j],'st':O[j]-2*ATR[j-1],'hi':O[j],'prev':O[j]}; v*=1-rt/2
            elif pos and ex and exit_opp:
                v*=1+lev*(O[j]/pos['prev']-1); v*=1-rt/2; pos=None; nt+=1
            if pos:
                days+=1
                if L[j]<=pos['st']:
                    px_=min(pos['st'],O[j]); v*=1+lev*(px_/pos['prev']-1); v*=1-rt/2; pos=None; nt+=1
                else:
                    v*=1+lev*(C[j]/pos['prev']-1)-fee/252; pos['prev']=C[j]; pos['hi']=max(pos['hi'],Hh[j])
                    if trail and ATR[j]: pos['st']=max(pos['st'],pos['hi']-trail*ATR[j])
            eq.append(v)
        pk=eq[0]; dd=0
        for x in eq: pk=max(pk,x); dd=min(dd,x/pk-1)
        bh=1; be=[]
        for j in range(start,n):
            bh*=1+lev*(C[j]/(O[start] if j==start else C[j-1])-1)-fee/252; be.append(bh)
        pk=be[0]; bdd=0
        for x in be: pk=max(pk,x); bdd=min(bdd,x/pk-1)
        yrs=(n-start)/252
        return f"{D[start]}起 規則{lev}倍 40萬→{40*v:6.0f}萬 年化{(v**(1/yrs)-1)*100:5.1f}% 回檔{dd*100:4.0f}% 筆{nt} 在場{days/(n-start)*100:3.0f}% ｜ 死抱{lev}倍 40萬→{40*bh:6.0f}萬 年化{(bh**(1/yrs)-1)*100:5.1f}% 回檔{bdd*100:4.0f}%"
    NQS=series('20974+'); ESS=series('13874+')
    for nm,S in (('NQ散戶',NQS),('ES散戶',ESS)):
        for k in (1,2,4):
            Z=zs(S,'NonRept',k)
            print(f"{nm} {k}週 低z→NQ20日 ", halves(Z,NQp))
            print(f"{nm} {k}週 低z→費半20日", halves(Z,SOXp))
    print()
    for nm,S in (('NQ散戶',NQS),('ES散戶',ESS)):
        for k in (1,2,4):
            Z=zs(S,'NonRept',k)
            print(f"{nm}{k}週反向→NQ  ", rule(Z,NQp))
            print(f"{nm}{k}週反向→費半", rule(Z,SOXp))
    print("\n=== 疊加：平常抱著，散戶大賣（z≤−1.5）後 20 天加碼 ===")
    def overlay(Z, px, base, boost, hold=20, fee=0.0095):
        D,O,Hh,L,C=px; n=len(D); ev={}
        for d,z in Z.items():
            j=bisect.bisect_right(D,release(d))
            if j<n and z<=-1.5: ev[j]=1
        start=min(bisect.bisect_right(D,release(d)) for d in Z); v=1; eq=[]; until=-1
        for j in range(start+1,n):
            if j in ev: until=j+hold
            lev=boost if j<until else base
            v*=1+lev*(C[j]/C[j-1]-1)-fee*max(lev-1,0)/252; eq.append(v)
        pk=eq[0]; dd=0
        for x in eq: pk=max(pk,x); dd=min(dd,x/pk-1)
        yrs=(n-start)/252
        return f"40萬→{40*v:6.0f}萬 年化{(v**(1/yrs)-1)*100:5.1f}% 回檔{dd*100:4.0f}%"
    Z=zs(NQS,'NonRept',2)
    for px,pn in ((NQp,'NQ'),(SOXp,'費半')):
        for b,bo in ((1,1),(1,2),(1.5,1.5),(1.5,2.5),(2,2),(2,3)):
            print(f"{pn} 平常{b}倍、訊號後{bo}倍：", overlay(Z,px,b,bo))
