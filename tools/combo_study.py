"""研究：台指外資訊號＋美國散戶（CFTC）訊號整合成一套進出場，台指／費半／NQ 回測與五五組合。"""
import sys, bisect, statistics
exec(open('tools/cftc_study.py').read().split('if __name__')[0])
sys.path.insert(0,'/home/user/taifex-15m'); import foreign as F
fr=F.load(); fds=sorted(fr); nv=[fr[d]['net'] for d in fds]; ZT={}
for i in range(5,len(fds)):
    ch=[nv[k]-nv[k-5] for k in range(max(5,i-60),i)]
    if len(ch)<40: continue
    m=sum(ch)/len(ch); sd=(sum((x-m)**2 for x in ch)/len(ch))**.5
    if sd: ZT[fds[i]]=(nv[i]-nv[i-5])/sd
ZU=zs(series('20974+'),'NonRept',2)
PX={'TX':load(H+'tx_1d.csv'),'SOX':load(H+'sox_1d.csv'),'NQ':load(H+'nq_1d.csv')}
START='2018-08-20'
def atr(px):
    D,O,Hh,L,C=px; n=len(D); A=[None]*n
    for i in range(20,n): A[i]=sum(max(Hh[k]-L[k],abs(Hh[k]-C[k-1]),abs(L[k]-C[k-1])) for k in range(i-19,i+1))/20
    return A
def events(Z, D, same_day, rel=False):
    ev={}
    for d,z in Z.items():
        key=release(d) if rel else d
        j=bisect.bisect_right(D,key) if (rel or not same_day) else bisect.bisect_left(D,d)
        if j<len(D): ev[j]=z
    return ev
def sim(name, aLev=2.5, uLev=0.0, base=0.0, uEnter=False, uHold=20, tSame=False, uOnlyInTrade=False,
        fee=0.0095, rt=0.001, trail=3, k0=2, tExit=True, uStop=False):
    """aLev: T 波段在場時槓桿；uLev: 美國散戶恐慌後 uHold 天額外加的槓桿；base: 永遠持有的底倉
       uEnter: 散戶恐慌也可開啟波段（用同一套停損）"""
    D,O,Hh,L,C=PX[name]; n=len(D); A=atr(PX[name])
    eT=events(ZT,D,tSame); eU={j:z for j,z in events(ZU,D,False,True).items()}
    s=bisect.bisect_left(D,START); v=1.0; eq=[]; pos=None; until=-1; nt=0; prevlev=0; inm=0; dts=[]
    for j in range(s,n):
        zt=eT.get(j); zu=eU.get(j)
        if zu is not None and zu<=-1.5: until=j+uHold
        if pos and tExit and zt is not None and zt<=-1.5: pos=None; nt+=1
        if pos is None and A[j-1] and ((zt is not None and zt>=1.5) or (uEnter and zu is not None and zu<=-1.5)):
            pos={'st':O[j]-k0*A[j-1],'hi':O[j]}
        uon = j<until and (pos is not None or not uOnlyInTrade)
        lev = base + (aLev if pos else 0) + (uLev if uon else 0)
        # 隔夜跳空用昨天收盤時槓桿
        r = prevlev*(O[j]/C[j-1]-1) if j>s else 0
        v*=1+r; v*=1-rt*abs(lev-prevlev)/2
        if pos and L[j]<=pos['st']:
            px=min(pos['st'],O[j]); v*=1+lev*(px/O[j]-1); lev2=lev-aLev; v*=1-rt*aLev/2
            v*=1+lev2*(C[j]/px-1); pos=None; nt+=1; lev=lev2
        else:
            v*=1+lev*(C[j]/O[j]-1)
            if pos:
                pos['hi']=max(pos['hi'],Hh[j]); pos['st']=max(pos['st'],pos['hi']-trail*A[j])
        v*=1-fee*max(lev-1,0)/252; prevlev=lev; inm+=lev>0; eq.append(v); dts.append(D[j])
    return dts,eq,nt,inm/(n-s)
def stat(dts,eq):
    pk=eq[0]; dd=0
    for x in eq: pk=max(pk,x); dd=min(dd,x/pk-1)
    yrs=len(eq)/252; return eq[-1], (eq[-1]**(1/yrs)-1)*100, dd*100
def show(lab,r):
    dts,eq,nt,im=r; f,cagr,dd=stat(dts,eq)
    print(f"{lab:44s} 40萬→{40*f:6.0f}萬 年化{cagr:5.1f}% 回檔{dd:4.0f}% 筆{nt:3d} 在場{im*100:3.0f}%")
import random
def P(lab,r): show(lab,r)
print("== 費半 2倍：參數敏感度（外資晚一天＋美散戶恐慌進場）==")
for k0 in (1.5,2,2.5):
    for tr in (2.5,3,3.5):
        P(f"初始{k0}ATR 移動{tr}ATR", sim('SOX',2,uEnter=True,trail=tr,k0=k0))
for tr in (2.5,3,3.5): P(f"[只外資晚一天] 移動{tr}", sim('SOX',2,trail=tr))
print("\n== 費半 2倍 2011/6 起（前段只有美國訊號）==")
START='2011-06-01'
P("死抱2倍", sim('SOX',0,0,2)); P("只美散戶恐慌進場", sim('SOX',2,uEnter=True,tExit=False))
P("NQ 死抱2倍", sim('NQ',0,0,2)); P("NQ 只美散戶恐慌進場", sim('NQ',2,uEnter=True,tExit=False))
START='2018-08-20'
print("\n== 分段（2018/8–2022/6、2022/7–）費半2倍 ==")
for a,b in (('2018-08-20','2022-06-30'),('2022-07-01','2026-12-31')):
    START=a
    for lab,kw in (("死抱",dict(aLev=0,base=2)),("只外資晚一天",dict(aLev=2)),("外資晚一天＋美散戶",dict(aLev=2,uEnter=True)),("台指 外資2.5",dict(aLev=2.5)),("台指 外資+美散戶2.5",dict(aLev=2.5,uEnter=True))):
        nm='TX' if '台指' in lab else 'SOX'
        d,e,nt,im=sim(nm,**kw); cut=[x for x,dt in zip(e,d) if dt<=b]; f=cut[-1]/cut[0] if cut else 0
        pk=cut[0];dd=0
        for x in cut: pk=max(pk,x); dd=min(dd,x/pk-1)
        print(f" {a[:7]} {nm} {lab:16s} ×{f:5.2f} 回檔{dd*100:4.0f}%")
START='2018-08-20'
print("\n== 組合：一半台指（外資 2.5倍）＋一半費半（外資晚一天＋美散戶 2倍），每年初再平衡 ==")
def port(rA,rB,wa=.5):
    da,ea=rA[0],rA[1]; db,eb=rB[0],rB[1]; mb=dict(zip(db,eb))
    v=1; out=[]; ya=None; last_b=eb[0]; pa=ea[0]; pb=eb[0]; A_=wa; B_=1-wa; prevb=eb[0]
    for d,x in zip(da,ea):
        y=mb.get(d,last_b); last_b=y
        if ya and d[:4]!=ya: tot=A_*x/pa+B_*y/pb; A_=tot*wa; B_=tot*(1-wa); pa=x; pb=y
        ya=d[:4]; out.append(A_*x/pa+B_*y/pb)
    return da,out,0,1
for lab,a,b in (("台指外資2.5 + 費半外資晚一天2",sim('TX',2.5),sim('SOX',2)),
                ("台指外資2.5 + 費半(外資晚一天+美散戶)2",sim('TX',2.5),sim('SOX',2,uEnter=True)),
                ("台指(外資+美散戶)2.5 + 費半(外資晚一天+美散戶)2",sim('TX',2.5,uEnter=True),sim('SOX',2,uEnter=True)),
                ("死抱 台指2+費半2",sim('TX',0,0,2),sim('SOX',0,0,2))):
    P(lab,port(a,b))
