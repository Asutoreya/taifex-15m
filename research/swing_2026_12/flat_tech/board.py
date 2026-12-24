from fast import *
T=np.load('fast_T.npy'); names,off,I,S_,D_,X,E,F_=load(); nm=[n[1] for n in names]; k=CB.index((.75,.5)); k2=CB.index((.5,1.5)); k3=CB.index((1.,1.))
def row(n):
    m=nm.index(n); a=T[m,k]; b=T[m,k2]; return '%-36s 空手 %4d筆 勝%4.1f%% %+.3f t%5.1f｜全部 %5d筆 勝%4.1f%% %+.3f t%5.1f ｜｜ .5/1.5：空手 勝%4.1f%% %+.3f t%5.1f 全部 %+.3f t%5.1f'%(n,a[4],100*a[7],a[5],a[6],a[0],100*a[3],a[1],a[2],100*b[7],b[5],b[6],b[1],b[2])
print('常見指標排行：同一組停損 0.75／停利 0.5 ATR，最晚隔天日盤收')
L=[x for x in nm if x.startswith('60分K全|') and x.endswith('隔日收')]; L.sort(key=lambda n:-T[nm.index(n),k][5])
for n in L: print(row(n))
print('\n30 分K'); L=[x for x in nm if x.startswith('30分K全|') and x.endswith('隔日收')]; L.sort(key=lambda n:-T[nm.index(n),k][5])
for n in L: print(row(n))
print('\n15 分K（日夜盤、當盤出）'); L=[x for x in nm if x.startswith('15分K全|') and x.endswith('當盤出')]; L.sort(key=lambda n:-T[nm.index(n),k][5])
for n in L: print(row(n))
print('\n5 分K（日盤當沖）'); L=[x for x in nm if x.startswith('5分K日|')]; L.sort(key=lambda n:-T[nm.index(n),k][5])
for n in L: print(row(n))
print('\n每個家族的平均（.75/.5，空手日每筆，t 的中位數）')
import collections; g=collections.defaultdict(list)
for m,(f,n) in enumerate(names):
    if T[m,k][4]>=60: g[f].append((T[m,k][5],T[m,k][6],T[m,k][7]))
for f,v in g.items(): v=np.array(v); print('  %-10s %3d 種 每筆平均 %+.3f t 中位 %+.1f 勝率平均 %.1f%% 賺錢的比例 %.0f%%'%(f,len(v),v[:,0].mean(),np.median(v[:,1]),100*v[:,2].mean(),100*(v[:,0]>0).mean()))
