"""把『美國散戶 z≥+1.5 放空』也算進帳戶（線上會推，基準 104.1% 沒算）：差多少、每一筆、最痛的隔夜。"""
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/ver/s1')
from acct import *
for nm in('new','old'):
    R_,tx,st0=bt(nm); T_=R_['txS'][1]; print('\n==',nm,'散戶放空',len(T_),'筆'); print('  ',[(t['entryDate'],t['exitDate'],round((t['entry']/t['exit']-1)*100,1),t['why'][:6]) for t in T_])
    pr('  沒算（現在的基準）',A2(R_,tx,st0)); A=A2(R_,tx,st0,retail=True); pr('  算進去',A); r=daily(A); ds=[a[0] for a in A]
    if nm=='new': print('   2024/8',[(d,f'{x*100:+.1f}%') for d,x in zip(ds,r) if '2024-08-02'<=d<='2024-08-08'])
R_,tx,_=rules(start=S0,end=S1,small=True); pr('1.5 倍 沒算',A2(R_,tx,S0)); A=A2(R_,tx,S0,retail=True); pr('1.5 倍 算進去',A)
