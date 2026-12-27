"""直接量「轉變的力道」（不管幾天內翻過來）：力道越大，後面有沒有越好？等級相關＋最強三分之一 vs 其他。
力道：a＝|z| 本身、b＝z 三天內的變化、c＝訊號當天單日變化（標準差倍數）、d＝最近三天真正的新買賣（÷ 三天變化的標準差，不受舊資料掉出 5 天視窗影響）。"""
from events import *
from scipy.stats import spearmanr
nv=np.array([OLDP[d]['net'] for d in D]); z3=np.r_[np.full(3,np.nan),z0[3:]-z0[:-3]]; k1=np.array([(DAYL.get(d) or {}).get('k',np.nan) for d in D]); n3=np.full(n,np.nan)
for i in range(70,n): c=np.array([nv[j]-nv[j-3] for j in range(i-60,i)]); n3[i]=(nv[i]-nv[i-3])/c.std()
M=(('|z|',z0),('z 三天變化',z3),('當天單日變化',k1),('三天新買賣',n3))
def rep(lab,I,y,s):
    I=np.array(I); y=np.array(y,float); out=[]
    for nm,x in M:
        v=x[I]*s; ok=~np.isnan(v)&~np.isnan(y); r=spearmanr(v[ok],y[ok]); c=np.quantile(v[ok],2/3); h=v>=c; out.append(f'{nm} 相關 {r.statistic:+.2f}(p {r.pvalue:.2f}) 最強⅓ {np.mean(y[ok&h]):+.2f}／其他 {np.mean(y[ok&~h]):+.2f}')
    print(f'  {lab} {len(I)} 筆｜','｜'.join(out))
if __name__=='__main__':
    print('所有翻轉與進入極端區的第一天（ATR）')
    for s,nm,ks in ((-1,'z ≤ −1.5 放空',(1,2,5)),(1,'z ≥ +1.5 做多',(5,10,20))):
        f,w=ev(z0,s=s); I=np.sort(np.r_[f,w])
        for k in ks: rep(f'{nm} {k} 天',I,FA[k][I]*s,s)
    print('規則實際的單')
    P=[];Lg=[]
    for seg in ('old','new'):
        R_,tx,s0=run(seg); P+=list(ppct(R_).items()); Lg+=[(t['entryDate'],t['R']) for t in R_['txL'][1] if '期貨' in t['entryWhy']]
    rep('放空 1～2 天（%）',[ix[d]-1 for d,_ in P],[v for _,v in P],-1); rep('多單（期貨 z 進場，R）',[ix[d]-1 for d,_ in Lg],[v for _,v in Lg],1)
