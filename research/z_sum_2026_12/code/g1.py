"""最後名單：區塊重抽（20 天一塊、4,000 次）、前後段、舊段、加大後碰停損要賠多少、①②一起。"""
from f1 import *
from zs import Seg
s=Seg('new'); so=Seg('old'); Z,Zo=s.arr(ZT),s.arr(ZO); zp=so.arr(zold(P0)); e0,x0=s.base(Z,Zo); eo,xo=so.base(zp,np.full(so.n,np.nan)); kw=dict(etf=2.); B,rb,_=s.run(e0,x0,full=True,**kw); Bo=so.run(eo,xo,**kw)
S_=lambda z,N:np.nan_to_num(zroll(z,N),nan=0.)
def rep(N,a,ex=None,b=None): e=(S_(Z,N)>=a)|((S_(Zo,N)>=a)&s.up); x=(S_(Z,ex)<=-b) if ex else x0; e2=S_(zp,N)>=a; x2=(S_(zp,ex)<=-b) if ex else xo; return dict(ent=e&~x,ext=x),dict(ent=e2&~x2,ext=x2)
bl=lambda N,t:np.where(S_(Z,N)+S_(Zo,N)<=-t,0.,1.)
C={'置換 3天±3':rep(3,3,3,3),'置換 5天±5':rep(5,5,5,5),'置換 10天±8':rep(10,8,10,8),'只換進場 3天≥3':rep(3,3),'只換進場 4天≥3':rep(4,3),
 '加大 5天≥7.5':(dict(bst=S_(Z,5)>=7.5),dict(bst=S_(zp,5)>=7.5)),'加大 8天≥6':(dict(bst=S_(Z,8)>=6),dict(bst=S_(zp,8)>=6)),'加大 15天≥7.5':(dict(bst=S_(Z,15)>=7.5),dict(bst=S_(zp,15)>=7.5)),
 '不抱0050 5天≤−5':(dict(em=bl(5,5)),None),'不抱0050 6天≤−6':(dict(em=bl(6,6)),None),'不抱0050 6天≤−9':(dict(em=bl(6,9)),None),'不抱0050 8天≤−8':(dict(em=bl(8,8)),None),'5天≥7.5加大＋6天≤−6不抱':(dict(bst=S_(Z,5)>=7.5,em=bl(6,6)),None)}
T=len(rb); rng=np.random.default_rng(3); IDX=((rng.integers(0,T,(4000,T//20+1))[:,:,None]+np.arange(20))%T).reshape(4000,-1)[:,:T]
bt=lambda r:(np.log1p(r)[IDX].mean(1)*252, r[IDX].mean(1)/r[IDX].std(1)*252**.5); b0=bt(rb)
print('現行（理想部位、含成本、0050 照開盤換手）',B.round(2),'舊段',Bo[:3].round(2))
for k,(n_,o_) in C.items():
    n_=dict(n_); en,ex=n_.pop('ent',e0),n_.pop('ext',x0); r,q,_=s.run(en,ex,full=True,**n_,**kw); d=r-B; y=bt(q)
    if o_: o_=dict(o_); o=so.run(o_.pop('ent',eo),o_.pop('ext',xo),**o_,**kw)-Bo; os_=f'{o[0]:+.1f}/{o[1]:+.2f}'
    else: os_='沒有選擇權資料'
    print(f'{k:20s} {r[0]:.1f}/{r[1]:.2f}/{r[2]:.1f}｜前段 {d[3]:+.1f}/{d[4]:+.2f} 後段 {d[5]:+.1f}/{d[6]:+.2f}｜舊段 {os_}｜重抽贏現行 年化{np.mean(y[0]>b0[0]):.0%} 夏普{np.mean(y[1]>b0[1]):.0%}')
b5=nxt(S_(z,5)>=7.5); b15=nxt(S_(z,15)>=7.5); k6=nxt(S_(z,6)+S_(zo,6)<=-6)
for small in(False,True):
    R0=rules(end=E_,small=small); print('== 40 萬',small)
    for lab,b,k in(('現行',(),()),('5 天≥7.5 加大',b5,()),('6 天≤−6 不抱 0050',(),k6),('兩個一起',b5,k6),('15天≥7.5加大＋6天不抱',b15,k6)):
        v=run2(R0,small,b,block=k); line(lab,v); q=np.array([(x[1]*x[3],x[2]*x[3]) for x in G['LOGB']]) if b else None
        if b: print(f'      加大 {len(q)} 次；加大那天離停損：不加平均賠 {q[:,0].mean():.0f}%（最多 {q[:,0].max():.0f}%），加了平均 {q[:,1].mean():.0f}%（最多 {q[:,1].max():.0f}%）',G['LOGB'][-3:])
