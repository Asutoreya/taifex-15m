"""公開申購抽籤：40 萬／100 萬帳戶、一個人、只申購截止日溢價 ≥10% 的。賣價折扣 0／5／10%。"""
import sys; src=open('/tmp/claude-0/s/639170154110/scratchpad/w/lot1.py').read().split("print('溢價 中位")[0]; exec(src)
yrs=(x.draw.max()-x.draw.min()).days/365.25; rng=np.random.default_rng(1)
for cap in (100000,400000,1000000):
    for lo in (.1,.2,.3):
        g=x[(x.prem>=lo)&(x.cap<=cap)]; W=rng.random((20000,len(g)))<g.p.values; r=[]
        for h in (0,.05,.1):
            P=g.px*(1-h); pay=((P-g.off)*g.sh-50-P*g.sh*.004425).values; tot=(W*pay).sum(1)-20*len(g); one=np.array([(W[:,g.y.values==y]*pay[g.y.values==y]).sum(1)-20*(g.y.values==y).sum() for y in range(2020,2026)]); r.append('打%3.0f%%：期望 %6.0f 元/年（中位年 %5.0f、賠錢年 %2.0f%%、6.7 年都算仍賠 %2.0f%%）'%(100-100*h,ev(g,h).sum()/yrs,np.median(one),100*(one<0).mean(),100*(tot<0).mean()))
        print('帳戶 %7d 溢價≥%2.0f%% 每年 %3.0f 檔 中 %.2f 張 平均本金 %6.0f ｜'%(cap,lo*100,len(g)/yrs,g.p.sum()/yrs,g.cap.mean()),'｜'.join(r))
