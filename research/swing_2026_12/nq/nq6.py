"""美國帳戶：費半規則（USD）vs 那斯達克趨勢規則（QLD）vs 各半；那斯達克趨勢規則長期的最大回檔在哪。"""
exec(open('nq4.py').read().split("print('2018/8～2026/12/11")[0])
print('=====')
SXb=LB.SX
eS=np.array([x[1] for x in acct(SXb,Q['soxL'],'2018-08-09','2026-12-11',mode='fixed',fixed=2.0)]); DS_=[x[0] for x in acct(SXb,Q['soxL'],'2018-08-09','2026-12-11',mode='fixed',fixed=2.0)]
DUn=D[bisect.bisect_left(D,'2018-08-09'):bisect.bisect_right(D,'2026-12-11')]
eN=np.array([eNQ_us[max(bisect.bisect_right(DUn,d)-1,0)] for d in DS_])
def S(e):
    e=np.asarray(e); r=np.diff(np.log(e)); yrs=len(e)/252; dd=e/np.maximum.accumulate(e)-1
    return f"年化 {(e[-1]**(1/yrs)-1)*100:5.1f}%／回檔 {dd.min()*100:6.1f}%／Sharpe {r.mean()/r.std()*np.sqrt(252):.2f}"
rs=np.r_[0,np.diff(eS)/eS[:-1]]; rn=np.r_[0,np.diff(eN)/eN[:-1]]
print('美國帳戶 2018/8～2026/12/11（理想部位、每邊 0.05%）')
print('  費半規則（USD 2 倍）     ',S(eS))
print('  那斯達克趨勢規則（最多 2 倍）',S(eN))
print('  各半（每天再平衡）       ',S(np.cumprod(1+0.5*rs+0.5*rn)))
print('  各半（不再平衡）         ',S(0.5*eS+0.5*eN))
print(f'  兩者每天報酬相關 {np.corrcoef(rs[1:],rn[1:])[0,1]:.2f}')
dd=lambda e:(e/np.maximum.accumulate(e)-1)
k=int(np.argmin(dd(eS))); p=int(np.argmax(eS[:k+1])); print('  費半規則最大回檔',DS_[p],'→',DS_[k], f'同期那斯達克規則 {(eN[k]/eN[p]-1)*100:+.1f}%')
# 那斯達克趨勢規則長期（沒有外資 z，2.0 倍上限）
Wl=np.minimum(2.0,L40*T200b)
for s_ in ('1990-01-02','2000-01-03','2010-01-04'):
    r=bt(Wl,s_,'2026-12-11'); e=r['eq']; ds=D[bisect.bisect_left(D,s_):bisect.bisect_right(D,'2026-12-11')]
    k=int(np.argmin(dd(e))); p=int(np.argmax(e[:k+1]))
    print(f'  那斯達克趨勢規則（無外資 z）{s_[:4]} 起：年化 {r["cagr"]:.1f}%／回檔 {r["dd"]:.1f}%（{ds[p]}→{ds[k]}）／Sharpe {r["sh"]:.2f}')
r=bt(np.ones(N),'2000-01-03','2026-12-11'); print(f'  對照：那斯達克買進持有 2000 起 年化 {r["cagr"]:.1f}%／回檔 {r["dd"]:.1f}%')
