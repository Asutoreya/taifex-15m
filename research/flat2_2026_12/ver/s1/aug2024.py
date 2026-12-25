"""規則手上有單時遇到的最大隔夜跳空（多、空都算），以及 2024/8/5、8/6 那兩天帳戶實際變化。"""
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/ver/s1')
from acct import *
for small in(False,True):
    R_,tx,_=rules(start=S0,end=S1,small=small); A=A2(R_,tx,S0); r=daily(A); ds=[a[0] for a in A]; B={b['d']:i for i,b in enumerate(tx)}
    print('\n'+('1.5 倍' if small else '標準倍數'))
    print('  2024/8：',[(d,f'{x*100:+.1f}%',A[i][3] if len(A[i])>3 else '') for i,(d,x) in enumerate(zip(ds,r)) if '2024-08-01'<=d<='2024-08-08'])
    q=[]
    for i in range(1,len(A)):
        d=ds[i]; b=tx[B[d]]; p=tx[B[d]-1]; g=b['o']/p['c']-1; l=A[i-1][2]*10*p['c']/(A[i-1][1]*4e9) if A[i-1][2] else 0
        sq=[x for x in R_['runs'] if x['entryDate']<d and (x['exitDate'] or '9999')>=d]
        if sq: l=-min(swing.lev_cap(p['c'],p['atr'],swing.LEV*(1.5 if small else 1),swing.RISK*(1.5 if small else 1))*1.25,3.75)
        if l: q.append((round(l*g*100,1),d,'多' if l>0 else '空',f'跳空 {g*100:+.1f}%',f'槓桿約 {abs(l):.1f}'))
    q.sort(); print('  隔夜跳空最痛 6 次（占前一天淨值 %）',q[:6]); print('  隔夜跳空最賺 4 次',q[::-1][:4])
    w=sorted(zip(r,ds))[:6]; print('  帳戶單日最差 6 天',[(d,f'{x*100:.1f}%') for x,d in w])
