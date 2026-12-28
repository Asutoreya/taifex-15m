"""小賠年份的原因：逐筆、出場方式、成本、全部日子對照、樣本數"""
from y0 import *
AP=PA/PC*100
def tab(l,q,qa):
    r,s,x,R=q; y=YR[r]; ra,_,xa,_=qa; ya=YR[ra]; fr=set(r); print('==',l)
    c=COST*100/AP[r]; gross=x+c
    for k in np.unique(y):
        m=y==k; o=np.array([i not in fr for i in ra])&(ya==k); print(k,'%2d筆 淨%+.2f 毛%+.2f 成本%.2f 停損%d(%.0f%%) 贏均%.2f 輸均%.2f 多%+.2f 空%+.2f | 同年規則有部位(不做)的日子 %d筆 平均%+.3f'%(m.sum(),x[m].sum(),gross[m].sum(),c[m].sum(),(R[m,1]==1).sum(),100*(R[m,1]==1).mean(),x[m&(x>0)].mean(),x[m&(x<=0)].mean(),x[m&(s>0)].sum(),x[m&(s<0)].sum(),o.sum(),xa[o].mean() if o.any() else np.nan))
tab('早盤',G,GA); tab('夜盤',N,NA)
for l,q,ys in (('早盤',G,(2019,2023)),('夜盤',N,(2019,2020,2021,2024))):
    r,s,x,R=q; print(l)
    for i in range(len(r)):
        if YR[r[i]] in ys: print('  ',DATES[r[i]],'多' if s[i]>0 else '空','%+.2f'%x[i],'停損' if R[i,1]==1 else '','ATR%%%.2f'%AP[r[i]])
# 同期全部日子
d=lambda ys,q:q[2][np.isin(YR[q[0]],ys)]
bad=(2019,2020,2021,2024); v=d(bad,NA); print('夜盤賠錢四年：全部晚上',desc(v)); v=d((2019,2023),GA); print('早盤賠錢兩年 全部日',desc(v))
# 機率：每年小賠是正常的嗎
rng=np.random.default_rng(3); g,n=G[2],N[2]; ny=np.array([(YR[N[0]]==k).sum() for k in range(2017,2027)]); gy=np.array([(YR[G[0]]==k).sum() for k in range(2015,2027)])
for e in (1.,.5):
    a=g-(1-e)*g.mean(); b=n-(1-e)*n.mean(); K=20000
    ga=np.stack([rng.choice(a,(K,k)).sum(1) for k in gy],1); nb=np.stack([rng.choice(b,(K,k)).sum(1) for k in ny],1); co=ga.copy(); co[:,2:]+=nb
    print('優勢x%.1f 一年賠錢機率：早盤%.0f%% 夜盤%.0f%% 合計%.0f%%；賠錢年數平均 %.1f/12 %.1f/10 %.1f/12；夜盤≥4年 %.0f%%'%(e,100*(ga<0).mean(),100*(nb<0).mean(),100*(co<0).mean(),(ga<0).sum(1).mean(),(nb<0).sum(1).mean(),(co<0).sum(1).mean(),100*((nb<0).sum(1)>=4).mean()))
print('夜盤各年',ny,'一年賠機率',(100*(nb<0).mean(0)).round())
