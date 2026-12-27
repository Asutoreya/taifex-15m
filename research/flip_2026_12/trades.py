"""規則實際做的單：快速翻轉的那幾筆有沒有比較好。R＝全倉停損一次；放空＝外資轉空後放空 1～2 天，1 倍的 %。"""
from lib import *
rng=np.random.default_rng(1)
def pv(a,b,m=5000):
    x=np.r_[a,b]; d=np.mean(a)-np.mean(b); k=len(a); return np.mean([(lambda p:p[:k].mean()-p[k:].mean())(rng.permutation(x))>=d for _ in range(m)])
def show(lab,a,b,u):
    a,b=np.array(a),np.array(b)
    if len(a) and len(b): print(f'  {lab}：快 {len(a)} 筆 {a.mean():+.2f}{u}（勝率 {(a>0).mean()*100:.0f}%）｜慢 {len(b)} 筆 {b.mean():+.2f}{u}（{(b>0).mean()*100:.0f}%）｜打亂後差距 ≥ 真的 {pv(a,b)*100:.0f}%')
if __name__=='__main__':
    L=[];P=[]
    for seg in ('old','new'):
        R_,tx,s0=run(seg); gl,hp,gp=tags(R_,tx,ZP); f={t['entryDate']:'期貨' in t['entryWhy'] for t in R_['txL'][1]}
        L+=[(d,gl[d],r,f[d]) for d,r in lR(R_).items()]; P+=[(d,hp[d],gp[d],r) for d,r in ppct(R_).items()]
    SEG=(('全部',''),('2015/6～2018/8','2018-08-08'),('2018/8～2022/9','2022-10-01'),('2022/10～2026/12','2099')); lo=dict(zip([s[0] for s in SEG[1:]],('','2018-08-08','2022-10-01')))
    def part(X,nm): hi=dict(SEG)[nm]; return X if not hi else [x for x in X if lo[nm]<=x[0]<hi]
    print('台指做多：訊號日離上次 z ≤ −1.5 幾天')
    for nm,_ in SEG: X=part(L,nm); show(f'5 天內 {nm}',[x[2] for x in X if x[1]<=5],[x[2] for x in X if x[1]>5],'R')
    for G in (3,7,10): show(f'{G} 天內 全部',[x[2] for x in L if x[1]<=G],[x[2] for x in L if x[1]>G],'R')
    X=[x for x in L if x[3]]; show('5 天內 只看期貨 z 進場',[x[2] for x in X if x[1]<=5],[x[2] for x in X if x[1]>5],'R')
    print('放空：前一筆多單抱幾天就被翻（一進場又馬上退場）')
    for nm,_ in SEG: X=part(P,nm); show(f'5 天內 {nm}',[x[3] for x in X if x[1]<=5],[x[3] for x in X if x[1]>5],'%')
    for G in (3,7,10): show(f'{G} 天內 全部',[x[3] for x in P if x[1]<=G],[x[3] for x in P if x[1]>G],'%')
    print('放空：訊號日離上次 z ≥ +1.5 幾天（同一件事的另一種量法）')
    for G in (3,5,7,10): show(f'{G} 天內 全部',[x[3] for x in P if x[2]<=G],[x[3] for x in P if x[2]>G],'%')
    a=np.sort([x[3] for x in P if x[1]<=5])[::-1]; b=np.array([x[3] for x in P if x[1]>5]); d=a.mean()-b.mean(); se=(a.var(ddof=1)/len(a)+b.var(ddof=1)/len(b))**.5; k=((1.645+.84)**2*(a.var(ddof=1)+b.var(ddof=1)*len(a)/len(b)))/d**2
    print(f'  快的 {len(a)} 筆：一年 {len(a)/11.5:.1f} 筆；拿掉最好 2 筆剩 {a[2:].mean():+.2f}%；差 {d:+.2f}% ± {se:.2f}；要八成把握驗證約需 {k:.0f} 筆＝{k/(len(a)/11.5):.0f} 年')
    # 費半（外資 z 進場）
    R_,tx,s0=run('new'); fz=sorted(ZP)
    def back(d):
        j=bisect.bisect_left(fz,d)-1
        while j>=0 and ZP[fz[j]]<1.5: j-=1
        return next((g for g in range(1,300) if j-g>=0 and ZP[fz[j-g]]<=-1.5),999)
    s=[(back(t['entryDate']),t['R']) for t in R_['soxL'][1] if '外資' in t['entryWhy']]; print('費半（外資 z 進場）'); show('5 天內 全部',[r for g,r in s if g<=5],[r for g,r in s if g>5],'R')
