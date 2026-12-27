"""所有的翻轉（不管規則手上有沒有單）：快（5 天內從另一邊翻過來）和慢，之後順著新方向的報酬。隔天開盤進、k 天後開盤出，ATR＝訊號日 20 日 ATR。"""
from lib import *
import json
T=TXP[[b['d'] for b in TXP].index('2015-02-24'):]; n=len(T); D=[b['d'] for b in T]; ix={d:i for i,d in enumerate(D)}; H=(1,2,5,10,20)
O=np.array([b['o'] for b in T]); AT=np.array([b['atr'] for b in T]); f_=lambda y,k:np.r_[y,np.full(1+k,np.nan)]
FA={k:f_((O[1+k:]-O[1:-k])/AT[:-1-k],k) for k in H}; FP={k:f_((O[1+k:]/O[1:-k]-1)*100,k) for k in H}
SEG=(('全部 2015/5～2026/12',0,n),('2015/5～2018/8',0,ix['2018-08-08']),('2018/8～2022/9',ix['2018-08-08'],ix['2022-10-03']),('2022/10～2026/12',ix['2022-10-03'],n))
def arr(Z):
    a=np.full(n,np.nan)
    for d,z in Z.items():
        if d in ix: a[ix[d]]=z
    return a
def ev(z,th=1.5,G=FAST,s=1):
    """第一天 z*s ≥ th：（G 天內出現過另一邊 ≤ −th 的＝快, 其他＝慢）的位置。"""
    f=[];w=[];prev=False;last=-9999
    for i in range(n):
        v=z[i]
        if v!=v: continue
        c=v*s>=th
        if c and not prev: (f if i-last<=G else w).append(i)
        if v*s<=-th: last=i
        prev=c
    return np.array(f,int),np.array(w,int)
SD=((-1,'翻空後放空'),(1,'翻多後做多')); z0=arr(ZP); zo=arr(ZOP)
if __name__=='__main__':
    print('一、快 vs 慢（%；括號＝順著方向的比例）')
    for s,nm in SD:
        f0,w0=ev(z0,s=s)
        for lab,a,b in SEG:
            f,w=(x[(x>=a)&(x<b)] for x in (f0,w0)); g=lambda x,k:f'{np.nanmean(FP[k][x])*s:+.2f}({np.nanmean(np.where(np.isnan(FP[k][x]),np.nan,FP[k][x]*s>0))*100:.0f}%)'
            print(f'  {nm} {lab} 快{len(f)}/慢{len(w)} ',' '.join(f'{k}天 {g(f,k)}/{g(w,k)}' for k in H))
    print('\n二、+2 ↔ −2（5 天內）逐筆，順向報酬 %（1/2/5/10/20 天）')
    for s,nm in SD:
        f,w=ev(z0,2.,5,s); print(' ',nm,len(f),'次')
        for i in f: g=next(g for g in range(1,6) if z0[i-g]*s<=-2); print('    ',D[i],f'{z0[i-g]:+.2f} → {z0[i]:+.2f}（{g} 天）',' '.join(f'{FP[k][i]*s:+6.1f}' for k in H))
        print('     平均',' '.join(f'{np.nanmean(FP[k][f])*s:+.2f}' for k in H),f'；沒有快速翻轉的 |z|≥2（{len(w)} 次）',' '.join(f'{np.nanmean(FP[k][w])*s:+.2f}' for k in H))
    print('\n三、訊號日（|z|≥1.5 每一天）依「上週的 z」分組，ATR（1/2/5/10/20 天）')
    nv=np.array([OLDP[d]['net'] for d in D]); q=np.full(n,np.nan); zz5=np.full(n,np.nan)
    for i in range(70,n): sd=np.array([nv[k]-nv[k-5] for k in range(max(5,i-60),i)]).std(); zz5[i]=(nv[i]-nv[i-5])/sd; q[i]=(nv[i-5]-nv[i-10])/sd
    for s,nm in SD[::-1]:
        for a,b,l in ((-99,-1.5,'上週強烈反方向＝快速翻轉'),(-1.5,-.5,'上週小幅反方向'),(-.5,.5,'上週沒動'),(.5,99,'上週同方向')):
            m=(zz5*s>=1.5)&(q*s>=a)&(q*s<b); print(f'  {nm} {l} {m.sum()} 天',' '.join(f'{np.nanmean(FA[k][m])*s:+.2f}' for k in H))
    print('\n四、108 種算法（z 天數 4/5/6 × 視窗 40/60/90 × 門檻 1.25/1.5/1.75 × 3/5/7/10 天內）：快的比較好的比例（差的中位，ATR）')
    ZS=[arr(zc(OLDP,l,w)) for l in (4,5,6) for w in (40,60,90)]
    for s,nm in SD:
        E=[ev(z,th,G,s) for z in ZS for th in (1.25,1.5,1.75) for G in (3,5,7,10)]
        for lab,a,b in SEG:
            o=[]
            for f,w in E: f=f[(f>=a)&(f<b)]; w=w[(w>=a)&(w<b)]; o.append([(np.nanmean(FA[k][f])-np.nanmean(FA[k][w]))*s if len(f) and len(w) else np.nan for k in H])
            o=np.array(o); print(f'  {nm} {lab}',' '.join(f'{k}天 {np.nanmean(np.where(np.isnan(o[:,j]),np.nan,o[:,j]>0))*100:.0f}%({np.nanmedian(o[:,j]):+.2f})' for j,k in enumerate(H)))
    print('\n五、整段錯開日期的檢定（所有位移）：快−慢（ATR），括號＝錯開的有幾成 ≥ 真的（越大＝越不像「快的比較強」）')
    def sh_(z,lab,G=5,th=1.5):
        v0=min(np.where(~np.isnan(z))[0]); m=n-v0
        for s,nm in SD:
            f,w=ev(z,th,G,s); o=[]
            for k in H: y=FA[k]*s; g=lambda u:np.nanmean(y[v0+(f-v0+u)%m])-np.nanmean(y[v0+(w-v0+u)%m]); r=g(0); o.append(f'{k}天 {r:+.2f}({np.mean([g(u)>=r for u in range(25,m-25)])*100:.0f}%)')
            print(f'  {lab} |z|≥{th} {G}天內 {nm} 快{len(f)}/慢{len(w)}',' '.join(o))
    sh_(z0,'期貨 z'); sh_(z0,'期貨 z',5,2.); sh_(z0,'期貨 z',10); sh_(zo,'選擇權 z')
    RL=json.load(open(os.path.join(RS,'research','swing_2026_12','rolls.json'))); sp=np.zeros(n)
    for d,v in RL.items():
        if d in ix: sp[ix[d]]+=v
    cs=np.cumsum(sp); print('\n六、扣掉換月價差後（ATR，快/慢）')
    for s,nm in SD:
        f,w=ev(z0,s=s); y={k:f_((O[1+k:]-cs[1+k:]-O[1:-k]+cs[1:-k])/AT[:-1-k],k) for k in H}; print(' ',nm,' '.join(f'{k}天 {np.nanmean(y[k][f])*s:+.2f}/{np.nanmean(y[k][w])*s:+.2f}' for k in H))
