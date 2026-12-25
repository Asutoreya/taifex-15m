import csv,pickle,numpy as np
S='/tmp/claude-0/s/639170154110/scratchpad/'; T,QM,EM,SL=pickle.load(open(S+'ver/s3/tab.pkl','rb')); me={a:(s,r) for a,s,r in pickle.load(open(S+'ver/s3/mine50.pkl','rb'))}; by={t['ev']:t for t in T}
P={p['晚上']:p for p in csv.DictReader(open(S+'prop/trades_night50.csv'))}
fmt=lambda e:(f"{e} 我：類別 {by[e]['cat']}({by[e]['st0']}→{by[e]['st1']}{by[e]['why']}) G {by[e]['G']:+.3f}(調整後 {by[e]['Gadj']:+.3f},{by[e]['how']}) Q {by[e]['q'][QM.index(30)]:+.3f} 隔天差 {by[e]['gap']}" if e in by else e+' 我沒有這晚')
print('他有我沒有'); [print('  ',fmt(e),'｜他',P[e]['G'],P[e]['Q'],P[e]['淨損益ATR']) for e in P if e not in me]
print('我有他沒有'); [print('  ',fmt(e),'r',round(me[e][1],3)) for e in me if e not in P]
B=[e for e in P if e in me]; df=np.array([me[e][1]-float(P[e]['淨損益ATR']) for e in B]); print('共同',len(B),'損益差 最大',abs(df).max().round(4),'方向不同',sum(me[e][0]!=int(P[e]['方向']) for e in B)); [print('  ',fmt(e),'｜他',P[e],'我 r',round(me[e][1],3)) for e,x in zip(B,df) if abs(x)>.01]
g=np.array([abs(by[e]['G']-float(P[e]['G'])) for e in B]); print('G 差最大',g.max().round(3),'共同平均',np.mean([me[e][1] for e in B]).round(4),np.mean([float(P[e]['淨損益ATR']) for e in B]).round(4))
