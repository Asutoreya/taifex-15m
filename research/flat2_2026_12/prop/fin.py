"""FIN 兩份規格要用的總表：(A) 夜盤單擴大到抱 0050 的晚上＋同向；(B) 早盤修正（空手）。前後兩段、拿掉最好 5 筆、成本加倍、延後、逐年、鄰近參數、40 萬整數口。"""
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/prop')
from h1 import *
import n3 as N
fr=pd.read_csv(PK+'free.csv').set_index('date'); USO=np.array([bool(fr.usopen.get(d,False)) for d in DATES]); NF=np.array([bool(fr.nfree.get(d,False) and fr.nextcal.get(d,False) and fr.usopen.get(d,False)) for d in DATES])
KN=np.array([d>='2017-05-16' for d in DATES]); H1_=YR<=2021; H2_=YR>=2022
g=lambda z:(lambda z:'%d 筆 勝%.0f%% %+.3f t%.1f'%(len(z),(z>0).mean()*100,z.mean(),tstat(z)) if len(z)>2 else '%d 筆'%len(z))(z[np.isfinite(z)])
def dd(z): z=z[np.isfinite(z)]; e=np.cumsum(z); return (e-np.maximum.accumulate(np.r_[0,e])[1:]).min()
def block(name,x,M,x2,dl,x5):
    z=x[M]; print(f'{name}：{g(z)}，回落 {dd(z):.1f} ATR，最多連虧 {max([len(k) for k in "".join("L" if v<=0 else "W" for v in z[np.isfinite(z)]).split("W")]+[0])}｜前段 2017～21 {g(x[M&H1_])}｜後段 2022～26 {g(x[M&H2_])}｜拿掉最好 5 筆 {best5(z):+.3f}｜成本加倍 {g(x2[M])}｜停損 0.5 {g(x5[M])}'); print('    延後 '+'、'.join(f'{k} 分 {np.nanmean(v[M]):+.3f}' for k,v in dl)); print('    逐年 '+' '.join(f'{y}:{np.nansum(x[M&(YR==y)]):+.1f}({np.isfinite(x[M&(YR==y)]).sum()})' for y in range(2017,2027)))
E50=N.P51&USO; ES=N.P5&USO
if __name__=='__main__':
    B=N.both(30,.75); B2=N.both(30,.75,cost=.0005); B5=N.both(30,.5); DL=[(d,N.both(30,.75,delay=d)) for d in (1,3,5,10,15)]
    print('== A 夜盤（美開 30 分 >.15、隔天 08:45 出）')
    for sm,lab in ((1,'同向（和 13:45→美開同方向）'),(0,'不看方向（＝現行 night 的規則）'),(-1,'反向')):
        s=N.sig(0.,.15,30,sm); x=N.pnl(s,B)
        for nm,M in (('抱0050 且隔天有開',E50),('抱0050 含週五',ES),('空手（線上條件 free.csv）',NF),('兩種合計',E50|NF)): block(lab+' '+nm,x,M,N.pnl(s,B2),[(d,N.pnl(s,b)) for d,b in DL],N.pnl(s,B5))
    s=N.sig(0.,.15,30,1); x=N.pnl(s,B); print('抱0050 同向 做多',g(x[E50&(s>0)]),'做空',g(x[E50&(s<0)]))
    on=(day_o-nO[np.arange(ND),u+30])/PA; q=E50&np.isfinite(x); print('和 0050 那晚的隔夜報酬（用台指代）相關 %.2f'%np.corrcoef(x[q],on[q])[0,1])
    MMs=(15,20,30,45,60,75); H=[(tg,t0,mm,sl) for tg in (0.,.1,.2,.3) for t0 in (.05,.1,.15,.2) for mm in MMs for sl in (.5,.75,1.)]; BB={(mm,sl):N.both(mm,sl) for mm in MMs for sl in (.5,.75,1.)}
    for nm,M in (('抱0050隔天有開',E50),('空手（線上條件）',NF),('全部',N.OK)):
        for sm,lab in ((1,'同向'),(0,'不看方向'),(-1,'反向')):
            A=[N.pnl(N.sig(h[0],h[1],h[2],sm),BB[(h[2],h[3])])[M] for h in (H if sm else [h for h in H if h[0]==0.])]; m=np.array([np.nanmean(v) for v in A if np.isfinite(v).sum()>9]); t=np.array([tstat(v) for v in A if np.isfinite(v).sum()>9]); print(f'   鄰近 {nm} {lab} {len(m)} 組：平均中位 {np.median(m):+.3f}、正的 {(m>0).mean()*100:.0f}%、t 中位 {np.median(t):.2f}、最差 {m.min():+.3f}')
    print('\n== B 早盤修正（美開+90→05:00 >.4 → 08:45 逆勢 → 10:00）')
    L=(nC[:,-1]-nC[a,u+89])/PA; x=fade(L,.4,74,sl=.75); x2=fade(L,.4,74,sl=.75,cost=.0005); x5=fade(L,.4,74,sl=.5); dl=[(d,fade(L,.4,74,sl=.75,ent=d)) for d in (1,3,5,10,15)]
    for nm,M in (('空手',FLAT&KN),('抱0050',NOPOS&~FLAT&KN),('沒台指',NOPOS&KN),('季線下',~UP&KN&ok),('全部',ok&KN)): block(nm,x,M,x2,dl,x5)
    A=[]; 
    for k in (60,90,120):
        for th in (.3,.35,.4,.45,.5):
            for e in (59,74,89,104): A.append(fade((nC[:,-1]-nC[a,u+k-1])/PA,th,e,sl=.75))
    for nm,M in (('空手',FLAT&KN),('抱0050',NOPOS&~FLAT&KN),('季線下',~UP&KN&ok),('全部',ok&KN),('全部 2023～',ok&KN&(YR>=2023)),('空手 2023～',FLAT&KN&(YR>=2023))): m=np.array([np.nanmean(v[M]) for v in A]); t=np.array([tstat(v[M]) for v in A]); print(f'   鄰近 {nm} {len(m)} 組：平均中位 {np.median(m):+.3f}、正的 {(m>0).mean()*100:.0f}%、t 中位 {np.median(t):.2f}、最差 {m.min():+.3f}')
