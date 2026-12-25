"""H9 把『台指自己多走的』加進早盤修正單會不會更好？同一批日子比較：只用台指後段走勢 vs 加上美股同時段。"""
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/prop')
from h8 import *
R=np.full(ND,np.nan); U=R.copy(); T_=R.copy()
for k in ('NAS','UDF','UNF','NQ'):     # 後面的蓋掉前面的
    r,tx,us,b=resid(k); q=np.isfinite(r); R[q]=(r/A)[q]; U[q]=(b*us/A)[q]
L=(nC[:,-1]-nC[a,u+89])/PA; have=np.isfinite(R)&ok&KN; g=(dC[:,74]-day_o)/PA; c=COST*day_o/PA; y1=(dC[:,59]-day_o)/PA
MS=(('全部',ok),('季線下',~UP),('季線上',UP),('沒台指',NOPOS),('空手',FLAT),('抱0050',NOPOS&~FLAT))
def go(sig,lab,Y=g):
    z=np.where(have&(sig!=0),sig*Y-c,np.nan); print(lab.ljust(34),' ｜ '.join(n+' '+f(z[M]) for n,M in MS)); return z
print('有美股資料的日子',have.sum()); 
for th in (.3,.4,.5): go(np.where(abs(L)>th,-np.sign(L),0),f'只看台指後段 >{th}')
for th in (.3,.4,.5): go(np.where((abs(L)>th)&(np.sign(R)==np.sign(L)),-np.sign(L),0),f'台指後段 >{th} 且多走的同方向')
for th in (.3,.4,.5): go(np.where((abs(L)>th)&(np.sign(R)==np.sign(L))&(abs(R)>.1),-np.sign(L),0),f'台指後段 >{th} 且多走 >.1 同方向')
for th in (.3,.4,.5): go(np.where((abs(L)>th)&(np.sign(R)!=np.sign(L)),-np.sign(L),0),f'台指後段 >{th} 但多走的反方向')
E=.12*U+.4*R
for th in (.05,.06,.08,.1,.12): go(np.where(abs(E)>th,-np.sign(E),0),f'合成 .12美股+.4多走 >{th}')
for th in (.05,.06,.08,.1,.12): go(np.where((abs(E)>th)&(abs(E)>.0),-np.sign(E),0),f'合成 >{th}（09:45 出）',y1)
print('\n合成 >.08 逐年'); z=go(np.where(abs(E)>.08,-np.sign(E),0),'合成 >.08'); 
for n,M in MS: print('  ',n,' '.join(f'{y}:{np.nansum(z[M&(YR==y)]):+.1f}({np.isfinite(z[M&(YR==y)]).sum()})' for y in range(2017,2027)))
