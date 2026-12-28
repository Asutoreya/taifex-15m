"""用上線程式（tools/gap10.py 的 size()、risk_of()、both()）對研究的單重算：口數、逐年、合計停用線"""
import sys; sys.path.insert(0,'/tmp/w/s/w'); sys.path.insert(0,'/home/user/taifex-15m/tools')
from y7 import *
import gap10 as T
G5,N5=g2(sl=.5,mask=NOPOS),n2(sl=.5,mask=NF); PX=38000.
def go(cap,new):
    rows=[]
    for i,(q,q5) in enumerate(((QG,G5),(QN,N5))):
        for r,s,x,x5 in zip(q[0],q[1],q[2],q5[2]):
            a=round(PX*AP[r]/100,1); rk=T.risk_of(a,PX) if new else .02; k,sl=T.size(cap,a,rk); rows.append((r-(i*.5),YR[r],(x if sl==.75 else x5)*a*10*k/cap,a,x,x5,rk,i))
    rows.sort(); z=np.array([w[2] for w in rows]); y=np.array([w[1] for w in rows]); e=np.cumsum(z); T_=[z[y==k].sum()*100 for k in YY]
    live=[[],[]]
    for n,w in enumerate(rows): live[w[7]].append([f'{n:06d}',w[3],w[4],w[5],w[6]])
    b=T.both({'tx':{'atr':AP[-1]*PX/100,'close':PX},'gap10':{'live':live[0]},'night':{'live':live[1]}},cap)
    print('%.0f萬 %s 每年%+.1f%% 回落%.1f%% 賠錢年%d 最差%.1f%%'%(cap/1e4,'新' if new else '舊',z.sum()/11.53*100,(e-np.maximum.accumulate(np.r_[0,e])[1:]).min()*100,sum(t<0 for t in T_),min(T_)),'both():',b)
for c in (4e5,6e5,1e6): go(c,0); go(c,1)
print()
for c in (4e5,6e5,1e6,2e6,3e6):
    for new in (0,1):
        o=[]
        for q,q5 in ((QG,G5),(QN,N5)):
            z=0
            for r,x,x5 in zip(q[0],q[2],q5[2]):
                a=round(PX*AP[r]/100,1); k,sl=T.size(c,a,T.risk_of(a,PX) if new else .02); z+=(x if sl==.75 else x5)*a*10*k/c
            o.append(z*100)
        print('萬 %.0f'%(c/1e4),'新' if new else '舊','早盤每年 %.1f%%（11.53 年）夜盤每年 %.1f%%（9.6 年）'%(o[0]/11.53,o[1]/9.6))
go(2e6,1); go(3e6,1)
