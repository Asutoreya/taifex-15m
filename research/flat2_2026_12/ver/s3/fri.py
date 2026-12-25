"""順手查：規格引用的『全部晚上同向 +0.102』大多來自隔天沒開的晚上（週五、連假前）。這塊在外國指數也有嗎？風險多大？"""
import sys,warnings; warnings.simplefilter('ignore'); sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/ver/s3')
from q1c import *
import fxa
U=[t for t in T if t['us'] and t['gap']!=1 and np.isfinite(t['G'])]; G=np.array([t['G'] for t in U]); Q=np.array([[t['qo'][QM.index(m)] for m in MM] for t in U]); R=np.array([[[ [t['R'][EM.index(m),d,SL.index(s)] for s in SS] for d in(0,1)] for m in MM] for t in U]); C0=[t['cat'] for t in U]
K=np.c_[[np.array([c=='0050' for c in C0]),np.array([c=='空手' for c in C0]),np.array([c in('0050','空手') for c in C0]),np.ones(len(U),bool)]].T.astype(float); NM=['0050','空手','沒有台指單','全部']
o=grid(G,Q,R,K,minn=8); b=block(o); print('隔天沒開的晚上',len(U),'其中週五',sum(t['wd']==4 for t in U))
for f,fn in enumerate(['不分','同向','反向']): print(fn,{NM[c]:(int(b[4][f,c]),round(b[0][f,c],3),round(b[1][f,c],2),f'{b[3][f,c]*100:.0f}%') for c in range(4)})
rng=np.random.default_rng(6); n=len(U); Z=[]; D=[]
for s in rng.integers(5,n-5,600):
    x=block(grid(np.roll(G,s),np.roll(Q,s,0),R,K,minn=8)); Z.append(x[1]); D.append(dstat(grid(np.roll(G,s),Q,R,K,minn=8))[1])
Z=np.array(Z); D=np.array(D); print('平移：同向 全部 中位 t',round(b[1][1,3],2),'單塊 p',round(np.mean(Z[:,1,3]>=b[1][1,3]),3),'；同向−反向 p',round(np.mean(D[:,3]>=dstat(o)[1][3]),3))
j,k,l=EM.index(30),QM.index(30),SL.index(.75); a=[(t,t['R'][j,0 if t['qo'][k]>0 else 1,l]) for t in U if abs(t['qo'][k])>.15 and t['G']*t['qo'][k]>0]; r=np.array([x[1] for x in a]); print('台指 同向',st(r),'最差三筆',np.round(np.sort(r)[:3],2),'拿掉最好 5 筆',round(np.sort(r)[:-5].mean(),3)); g=[(round((t['o8']/t['c5']-1)*100,1),t['ev']) for t in U]; print('週末／連假缺口 最大跌',sorted(g)[:5]); nn=[x[1] for x in a if x[0]['cat'] in('0050','空手')]; print('沒有台指單的週五晚上 同向',st(nn))
n1=lambda z,w:(z['gc'] if w==0 else z['go'])!=1
for tab in('clk','own'):
    for a0,b0 in((2005,2012),(2013,2020)): fxa.line(f'外國 8 個 {tab} {a0}～{b0}',fxa.get(fxa.IX,tab,f=lambda z,w:n1(z,w)&(z['yr']>=a0)&(z['yr']<=b0)))
w1=lambda z,w:(z['gc'] if w==0 else z['go'])==1
print('平日晚上（規格要做的那種）前後段')
for tab in('clk','own'):
    for a0,b0 in((2005,2012),(2013,2020)): fxa.line(f'外國 8 個 {tab} {a0}～{b0}',fxa.get(fxa.IX,tab,f=lambda z,w:w1(z,w)&(z['yr']>=a0)&(z['yr']<=b0)))
