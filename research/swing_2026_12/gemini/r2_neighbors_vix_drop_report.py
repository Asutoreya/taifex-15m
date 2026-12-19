import pickle, numpy as np
OUT,DAYS=pickle.load(open('/tmp/s5.pkl','rb'))
P=lambda x,p:np.percentile(x,p)
for part,lab in (('full','全期 2018/8～2026/12'),('drop','拿掉 2026/3/9～3/31 進場的多單'),('cut','只跑到 2026/3/6')):
    print('\n'+lab)
    for vm in (1.0,1.25,1.5):
        r=[x[part] for x in OUT[vm]]; c=[x['cagr'] for x in r]; s=[x['sh'] for x in r]; d=[x['dd'] for x in r]; k=[x['cal'] for x in r]
        print(f"  VIX ×{vm}: 年化 中位 {P(c,50):.1f}%（5%～95% {P(c,5):.1f}～{P(c,95):.1f}）Sharpe 中位 {P(s,50):.2f}（最差 5% {P(s,5):.2f}）Calmar 中位 {P(k,50):.2f}（最差 5% {P(k,5):.2f}）回檔 中位 {P(d,50):.1f}% 最差 5% {P(d,5):.1f}% 最差 {min(d):.1f}%")
    # 逐組比較 ×1.5 vs ×1.0
    a=np.array([x[part]['sh'] for x in OUT[1.5]]); b=np.array([x[part]['sh'] for x in OUT[1.0]])
    ca=np.array([x[part]['cagr'] for x in OUT[1.5]]); cb=np.array([x[part]['cagr'] for x in OUT[1.0]])
    da=np.array([x[part]['dd'] for x in OUT[1.5]]); db=np.array([x[part]['dd'] for x in OUT[1.0]])
    print(f"  逐組 ×1.5 比 ×1.0：Sharpe 較高 {np.sum(a>b+1e-9)}/81、年化較高 {np.sum(ca>cb+1e-9)}/81、回檔較深 {np.sum(da<db-1e-9)}/81")
print('\n4～7 天（其他主參數）年化／回檔：')
for l in (4,5,6,7):
    s=' '.join(f"×{vm}: 全期 {DAYS[(vm,l)]['full']['cagr']:.0f}%/{DAYS[(vm,l)]['full']['dd']:.0f}% 拿掉 {DAYS[(vm,l)]['drop']['cagr']:.0f}%/{DAYS[(vm,l)]['drop']['dd']:.0f}% 到3月 {DAYS[(vm,l)]['cut']['cagr']:.0f}%/{DAYS[(vm,l)]['cut']['dd']:.0f}%" for vm in (1.0,1.5))
    print(f'  {l} 天 {s}｜拿掉的單 {DAYS[(1.5,l)]["dropped"]}')
# 加大單：81 組裡所有 size>1 的單 vs 一般單
for vm in (1.5,):
    big=[];norm=[]
    for x in OUT[vm]:
        for e,xd,w,sz,why in x['tr']:
            (big if sz>1 else norm).append((e,w/sz))   # 換成每 1 倍部位的 R
    bb=np.array([w for e,w in big]); nn=np.array([w for e,w in norm])
    bx=np.array([w for e,w in big if not ('2026-03-09'<=e<='2026-03-31')])
    print(f'\n81 組裡加大單 {len(bb)} 筆（每單位 R 平均 {bb.mean():+.2f}，勝率 {np.mean(bb>0)*100:.0f}%）、一般單 {len(nn)} 筆（{nn.mean():+.2f}，{np.mean(nn>0)*100:.0f}%）；拿掉 2026/3 的加大單 {len(bx)} 筆 平均 {bx.mean():+.2f}')
    from collections import Counter
    print('  加大單進場日期（81 組合計）：',Counter(e[:7] for e,w in big).most_common(12))
