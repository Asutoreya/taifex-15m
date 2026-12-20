"""最終版那斯達克趨勢規則（200 日線＋波動目標 40%、最多 2 倍、不用外資 z）的所有數字。"""
src=open('nq6.py').read()
exec(open('nq4.py').read().split("print('2018/8～2026/12/11")[0].replace("W_NQ=np.minimum(2.0,L40*T200b*k)","W_NQ=np.minimum(2.0,L40*T200b)"))
exec(src.split("print('=====')")[1].split("print('美國帳戶")[0])

import json
du=D[bisect.bisect_left(D,'2018-08-09'):bisect.bisect_right(D,'2026-12-11')]
bh=np.array([c[bisect.bisect_left(D,d)] for d in du]); bh=bh/bh[0]
def monthly(ds,e):
    m={}
    for d,v in zip(ds,e): m[d[:7]]=float(v)
    return m
S={'台指規則':monthly(DT,eTX/eTX[0]),'費半規則':monthly(DS_,eS/eS[0]),'那斯達克規則':monthly(du,eNQ_us/eNQ_us[0]),'那斯達克買進持有':monthly(du,bh)}
ms=sorted(set(S['台指規則'])&set(S['那斯達克規則'])&set(S['費半規則']))
rows=[]
for k,slug in (('台指規則','tx'),('費半規則','sox'),('那斯達克規則','nq'),('那斯達克買進持有','bh')):
    for m in ms: rows.append({'m':m,'s':k,'k':slug,'v':round(S[k][m],3)})
json.dump(rows,open('/tmp/chrows.json','w'),ensure_ascii=False)
print(len(rows), ms[0], ms[-1], {k:round(S[k][ms[-1]],2) for k in S})
e=eNQ_us; dd=e/np.maximum.accumulate(e)-1; k=int(np.argmin(dd)); p=int(np.argmax(e[:k+1])); print('NQ rule DD', du[p], du[k], round(dd.min()*100,1))
