import json
d=json.load(open("/tmp/s.json"));c=d["tx"]["close"];a=d["tx"]["atr"];T=d["systems"]["txLong"];H=d["systems"]["txShort"];P=d.get("postShort") or {};p=(T.get("pending") or {}).get("action");h=(H.get("pending") or {}).get("action");k=(d.get("usFilter") or {}).get("size",1);q=d.get("small");W=d.get("lev8") or {};b=min(2.5,.15/(2*a/c))
def ct(e):return any(s<e and (t is None or e<=t) for s,t in W.get("spans",[])) if e else bool(W.get("on"))
def pos(m,mx,sm):
 t=lambda e=None:(.8,2.4,0) if ct(e) else (m,mx,sm)
 if p=="enter":x=t();return "多單（下一個開盤進場）",min(x[1],x[0]*b*k)
 if P.get("status") in("pending","hold"):x=t(P.get("entryDate"));y=x[0]*b*d.get("postK",1.25);return "放空1～2天",min(x[1],y) if x[2] else y
 if T.get("pos") and p!="exit":v=T.get("lev") or {};return "多單",((v.get("small") if sm else None) or v)["eff"]
 if h=="enter" or (H.get("pos") and h!="exit"):return "空單",min(1.25,.075/(2*a/c))*(.8 if ct((H.get("pos") or {}).get("entryDate")) else 1)
 return "沒有台指部位",0
for n,r in [("標準倍數（100 萬以上）",pos(1,d.get("maxLev",3),0))]+([("小帳戶倍數（低於 100 萬）",pos(q["k"],q["max"],1))] if q else []):print("資料",d["tx"]["date"],"台指",c,"｜",n+("，行情差只用 0.8 倍" if W.get("on") else ""),"｜規則部位",r[0],round(r[1],2),"倍｜反向跳空超過",(str(round(15/r[1],1))+"%" if r[1] else "－"),"才會一次虧15%")
