from eng import *
at=(A/C)[S0:S1]; print('ATR% 分位',np.round(np.percentile(at*100,[5,25,50,75,90,95,99]),2), '最新',round(A[-1]/C[-1]*100,2))
e=[i for i in range(S0,S1) if ENT[i]]
print('--- 槓桿上限 × 每次停損風險')
for lm in(2,2.5,3,3.5,4):
    for rk in(.05,.06,.075,.10,.125,.15,.2):
        line(f'上限{lm} 風險{rk}',run(lmax=lm,risk=rk))
