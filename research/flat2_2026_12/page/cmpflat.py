"""頁面 flat2()／dayStat()／dayOff() 和 tools/gap10.py both()／mine() 對帳用的隨機情況（輸出 JSON；JS 那邊讀進去比）。"""
import json,random,sys
sys.path.insert(0,'/home/user/taifex-15m/tools'); import gap10 as G
R=random.Random(11); out=[]
for n in range(4000):
    atr=R.choice([1416.2,round(R.uniform(150,2600),1)]); cap=R.choice([400000,R.randint(60000,999999),R.randint(1000000,6000000),R.randint(150000,700000)]); mu=R.uniform(-.35,.15)
    def live(st):
        m,k=R.randint(0,30),[]
        for j in range(m):
            r=max(-.8,R.gauss(mu,.55)); a=round(atr*R.uniform(.5,1.4),1); k.append([f"20{27+j//24:02d}-{j//2%12+1:02d}-{j%2*14+R.randint(1,13):02d}",a,round(r,3),round(max(-.53,r) if R.random()<.8 else r,3)])
        return k
    sig={'tx':{'atr':atr,'date':'2027-01-04','close':38306.0}}
    for key in('gap10','night'):
        L=live(key); T=[dict(d=x[0],r=x[2],rS=x[3]) for x in L]; sig[key]={'start':G.START,'live':L,'stats':G.stats(T,'2026-12-28'),'statsS':G.stats(T,'2026-12-28','rS')}
    b=G.both(sig,cap); own=[G.mine(sig[k],cap,atr) for k in('gap10','night')]
    out.append(dict(sig=sig,cap=cap,b=b,own=own))
json.dump(out,open(sys.argv[1],'w')); print(len(out),'組，其中合計停用',sum(o['b']['stop'] for o in out),'、各自停用',sum(o['own'][0]['stop'] or o['own'][1]['stop'] for o in out),'、小帳戶版本',sum(G.size(o['cap'],o['sig']['tx']['atr'])[1]==.5 for o in out))
