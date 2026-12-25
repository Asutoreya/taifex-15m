"""高波動的單真的比較好嗎：原始差距、t、排列檢定（獨立打散／整段平移），還有『只看規則允許的日子』『全部日子』『同一年裡面比』『拿掉某一年』。"""
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/ver/s2')
from vol import *
rng=np.random.default_rng(1)
def diff(v,r,th): h=v>=th; return r[h].mean()-r[~h].mean() if h.any() and (~h).any() else np.nan
def rep(nm,L,th=.015,start='2011'):
    L=[t for t in L if t['d']>=start]; v=np.array([t['v'] for t in L]); r=np.array([t['r'] for t in L]); y=np.array([t['y'] for t in L]); h=v>=th; d0=diff(v,r,th)
    se=(r[h].var(ddof=1)/h.sum()+r[~h].var(ddof=1)/(~h).sum())**.5
    p1=np.mean([diff(rng.permutation(v),r,th)>=d0 for _ in range(4000)]); n=len(v); p2=np.mean([diff(np.roll(v,k),r,th)>=d0 for k in range(5,n-5)])
    # 同一年裡面比（扣掉每年的平均，再依波動分組）；只用兩組都有的年份
    num=den=0.
    for q in sorted(set(y)):
        a,b=r[(y==q)&h],r[(y==q)&~h]
        if len(a)>1 and len(b)>1: w=1/(1/len(a)+1/len(b)); num+=w*(a.mean()-b.mean()); den+=w
    f=lambda x:f'{len(x)} 筆 {x.mean():+.3f}（t {x.mean()/x.std(ddof=1)*len(x)**.5:.1f}）'
    print(f'{nm:26s} ≥{th*100:.1f}%：{f(r[h])}｜<：{f(r[~h])}｜差 {d0:+.3f} t {d0/se:.1f}｜打散 p {p1:.3f} 平移 p {p2:.3f}｜同一年裡比 {num/den:+.3f}（t {num/den**.5/r.std():.1f}）')
    return L
gA=[t for t in B if t['kind']=='g']; nA=[t for t in B if t['kind']=='n']
rep('gap10 允許的日子',G); rep('night 允許的晚上',N); rep('gap10 全部日子 2011 起',gA); rep('night 全部晚上 2017 起',nA)
rep('gap10 全部 2011～2018/7',[t for t in gA if t['d']<'2018-08']); rep('gap10 全部 2018/8～',[t for t in gA if t['d']>='2018-08']); rep('gap10 不允許的日子（抱台指單）',[t for t in gA if not t['ok']]); rep('night 不允許的晚上',[t for t in nA if not t['ok']])
print('\n門檻換一換（gap10 全部日子）'); 
for th in(.008,.01,.012,.0135,.015,.0175,.02,.025): rep('gap10 全部日子',gA,th)
print('\n逐年：波動≥1.5% 的筆數與平均（gap10 全部日子）'); y=sorted({t['y'] for t in gA})
for q in y:
    a=[t['r'] for t in gA if t['y']==q and t['v']>=.015]; b=[t['r'] for t in gA if t['y']==q and t['v']<.015]; print(q,f'高 {len(a):3d} 筆 {np.mean(a) if a else float("nan"):+.3f}｜低 {len(b):3d} 筆 {np.mean(b) if b else float("nan"):+.3f}')
