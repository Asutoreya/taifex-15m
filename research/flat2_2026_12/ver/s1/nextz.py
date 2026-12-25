"""12/28～1/5 外資期貨 z 碰到 +1.5 的機率（用過去 60／250 個單日變化重抽）：說明『漏訊號』的 bug 下週就可能踩到。"""
import csv,numpy as np
R=list(csv.DictReader(open('/home/user/taifex-15m/data/foreign.csv'))); n=np.array([float(r['net']) for r in R]); d=[r['date'] for r in R]
c5=lambda v:v[5:]-v[:-5]
sd=c5(n)[-60:].std(); print('最後',d[-1],'sd60',round(sd),'門檻 5 日變化',round(1.5*sd)); dy=np.diff(n)
for i,x in enumerate(('12/28','12/29','12/30','12/31')): print(x,'需要淨部位 ≥',round(n[-5+i]+1.5*sd),'比 12/24 多',round(n[-5+i]+1.5*sd-n[-1]))
print('單日變化標準差 近 60 天',round(dy[-60:].std()),'近 250 天',round(dy[-250:].std()))
rng=np.random.default_rng(3)
for w in(60,250):
    hit=np.zeros((40000,6),bool)
    for k in range(40000):
        v=list(n[-70:])
        for j in range(6):
            v.append(v[-1]+rng.choice(dy[-w:])); a=np.array(v); c=c5(a); z=c[-1]/c[-61:-1].std(); hit[k,j]=z>=1.5
    print('近',w,'天的變化重抽：每天剛好 z≥+1.5 的機率',(hit.mean(0)*100).round(0),'；到第 k 天為止出現過',[round(hit[:,:j+1].any(1).mean()*100) for j in range(6)])
