"""40 萬帳戶：只在進場那天看 5 天總和 ≥7.5／≥5（隔天開盤進場就 ×1.5）。"""
from f1 import *
Z5=np.nan_to_num(zroll(z,5),nan=-99)
for small in(False,True):
    R0=rules(end=E_,small=small); v=run2(R0,small); line('現行',v); L=R0[0]['txL'][1]; k='in' if 'in' in L[0] else next(k for k in L[0] if isinstance(L[0][k],str) and L[0][k][:2]=='20')
    if not small: print(L[0].keys(),k)
    en=[t[k] for t in L]
    for th in(7.5,5): b={d for d in en if d in IX and Z5[IX[d]-1]>=th}; v=run2(R0,small,b); line(f'進場時 5 天≥{th} {sorted(b)}',v); print('  加大',len(G['LOGB']),G['LOGB'][:8])
    v=run2(R0,small,nxt(Z5>=7.5)); line('途中 5 天≥7.5',v); print('  加大',len(G['LOGB']))
