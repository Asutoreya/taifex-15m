"""漏訊號的代價：隨機漏掉一些多單進場（swing.py 的 bug）→ 帳戶年化；選擇權訊號單獨進場的那 19 筆；反手放空照做（signals.py 會推）。"""
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/ver/s1')
from acct import *
R_,tx,st0=bt('new'); T_=R_['txL'][1]; opt=[t['entryDate'] for t in T_ if '外資期貨' not in t['entryWhy']]; al=[t['entryDate'] for t in T_]; pr('基準',A2(R_,tx,st0)); pr(f'選擇權單獨進場的 {len(opt)} 筆全漏',A2(R_,tx,st0,skip=set(opt)))
rng=np.random.default_rng(5)
for nm,L,p in (('選擇權單的 20%',opt,.2),('全部多單的 10%',al,.1),('全部多單的 20%',al,.2),('全部多單的 40%',al,.4)):
    x=[st3(A2(R_,tx,st0,skip={d for d in L if rng.random()<p})) for _ in range(60)]; print(f'隨機漏 {nm}：年化 平均 {np.mean([a[0] for a in x]):.0f}%、最差一成 {np.percentile([a[0] for a in x],10):.0f}%，夏普 {np.mean([a[1] for a in x]):.2f}')
# 晚一天才進場（隔天 08:45 才看到）
ix={b['d']:i for i,b in enumerate(tx)}
def late1(d,k):
    i=ix[d]; return tx[i+1]['o']/tx[i]['o'] if i+1<len(tx) and k in('in',) else 1.
print('多單晚一天進（價格換成隔天開盤，部位照舊）',st3(A2(R_,tx,st0,xo=late1)))
def lateo(d,k):
    i=ix[d]; return tx[i+1]['o']/tx[i]['o'] if i+1<len(tx) and k in('out','pin') else 1.
print('出場晚一天',st3(A2(R_,tx,st0,xo=lambda d,k:lateo(d,k) if k=='out' else 1.)))
