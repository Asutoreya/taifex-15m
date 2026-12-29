"""⑨ 40 萬台灣帳戶、整數口、含成本、線上完整規則（含美國散戶放空、行情差 0.8）。加大＝開盤把手上口數×m，總槓桿上限 cap。"""
from slib import *
import live_backtest as LB
_s=inspect.getsource(LB.account).replace('def account(','def account_b(')
_a='        for tab,kind in ((shs,\'post\'),(rs,\'retail\')):'; assert _s.count(_a)==1
_s=_s.replace(_a,'''        if cur is None: bd=False
        elif not bd and d in BST and not (NOCUT and tk(d)[0]<1):
            bd=True; lv=(q*mult*o+2*e2)/eq; tg=lv*MUL if not HALF else (lv/cur['size'] if cur['size']<1 and not (cur.get('top') and cur['top']['date']<=d) else lv); tg=min(tg,CAPS if R_.get('small') else CAP)
            if tg>lv:
                n2,m2=buy(tg,o)
                if n2*o*mult+2*m2>q*mult*o+2*e2: eq-=abs(n2-q)*cost*mult+abs(m2-e2)*(.0005 if m2>e2 else .0015); LOGB.append((d,round(lv,2),round((n2*o*mult+2*m2)/eq,2),round((o-STOP(cur,d))/o*100,1))); q,e2=n2,m2
'''+_a).replace('n2,m2=buy(tg,o); eq-=abs(n2-q)','n2,m2=buy(tg,o); n2,m2=(n2,m2) if not bd or n2*o*mult+2*m2>q*mult*o+2*e2 else (q,e2); eq-=abs(n2-q)').replace("last2=None","last2=None; bd=False")
G=LB.__dict__; IXT={b['d']:i for i,b in enumerate(TN)}
def STOP(t,d):
    """d 開盤前的停損價。"""
    a=IXT[t['entryDate']]; k=IXT[d]; s=t['entry']-2*TN[a-1]['atr']; e=t['entry']
    for i in range(a,k): e=max(e,TN[i]['h']); s=max(s,e-3*TN[i]['atr'])
    return s
G.update(BST=set(),MUL=1.,HALF=False,CAP=3.,CAPS=3.75,NOCUT=False,LOGB=[],STOP=STOP); exec(compile(_s,'acctb','exec'),G); account_b=G['account_b']
M=10*36915/10700
def run_(small,bst=(),mul=1.,half=False,cap=3.,caps=3.75,R=None):
    G.update(BST=set(bst),MUL=mul,HALF=half,CAP=cap,CAPS=caps); G['LOGB'].clear(); return account_b(R or RR[small][0],RR[small][1],mult=M,retail=True)
if __name__=='__main__':
    E_='2026-12-28'; RR={s:rules(end=E_,small=s) for s in(False,True)}; D=[b['d'] for b in RR[False][1]]
    bd=lambda th:{D[i+1] for i in range(len(D)-1) if ZT.get(D[i],0)>=th}
    for small in(False,True):
        a=account(RR[small][0],RR[small][1],mult=M,retail=True); print('==','1.5 倍（低於 100 萬）' if small else '標準倍數'); s0=line('現行',a); assert abs(run_(small)[-1][1]-a[-1][1])<1e-9
        for lab,th,m,h,c in(('z≥2.5 ×1.25',2.5,1.25,False,3.75),('z≥2.5 ×1.5',2.5,1.5,False,3.75),('z≥3 ×1.25',3,1.25,False,3.75),('z≥3 ×1.5',3,1.5,False,3.75),('z≥2.5 半倉補全倉',2.5,1.,True,3.75),('z≥3 半倉補全倉',3,1.,True,3.75)):
            v=run_(small,bd(th),m,h); line(lab,v); L=list(G['LOGB']); q=np.array([(x[2]*x[3],x[1]*x[3]) for x in L]); print(f'      {len(L)} 次；加完碰停損要賠帳戶 平均 {q[:,0].mean():.0f}% 最多 {q[:,0].max():.0f}%（不加：平均 {q[:,1].mean():.0f}% 最多 {q[:,1].max():.0f}%）；槓桿最多 {max(x[2] for x in L)}')
    # 每年
    for small in(False,True):
        y=lambda v:{Y:round((np.array([x[1] for x in v if x[0][:4]==Y])[-1]/([1.]+[x[1] for x in v if x[0][:4]<Y])[-1]-1)*100) for Y in sorted({x[0][:4] for x in v})}
        print(small,'現行',y(run_(small))); print(small,'z≥2.5×1.5',y(run_(small,bd(2.5),1.5)))
    print(G['LOGB'])
