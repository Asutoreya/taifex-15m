"""頁面文字裡用到的數字。"""
from page_data import *
print('=====')
for nm,kw in (('舊',dict(etf2=False,volw=False,add=False)),('+正2',dict(volw=False,add=False)),('+0050波動',dict(add=False)),('+補槓桿',{}),('空手現金',dict(sw=0)),('不放空2天',dict(short=False)),('不補倉不補口',dict(add=False,top=False)),('含散戶空',dict(retail=True))):
    line(nm,account(R_,tx,mult=M,**kw))
Rn,_,_=rules(end='2026-12-17',f=NOF); line('沒有美股濾網',account(Rn,tx,mult=M))
opt=[x for x in t if '選擇權' in x['entryWhy'] and '外資期貨' not in x['entryWhy']]; fut=[x for x in t if x not in opt]
f=lambda a:(len(a),round(np.mean([x['wR'] for x in a]),2),round(np.mean([x['wR']>0 for x in a])*100))
print('選擇權進場',f(opt),'期貨進場',f(fut),'半倉',f([x for x in t if x['size']<1]),'全倉',f([x for x in t if x['size']==1]))
print('被擋',len(R_['skipped']),sorted({x['date'][:7] for x in R_['skipped']}))
h=[(pd2-pd1).days for x in t for pd1,pd2 in [(datetime.date.fromisoformat(x['entryDate']),datetime.date.fromisoformat(x['exitDate']))]]; print('持有天數 中位',np.median(h),'平均',np.mean(h),max(h))
print('停損出場',sum('停損' in x['why'] for x in t),'外資轉空',sum('停損' not in x['why'] for x in t))
v=np.array([x[1] for x in A]); pk=np.maximum.accumulate(v); dd=v/pk-1; i=dd.argmin(); print('最大回檔在',A[i][0],'高點',A[int(v[:i+1].argmax())][0])
inm=np.mean([x[2]>0 or x[3]>0 for x in A]); hs=np.mean([x[5]>0 for x in A]); print('多單時間',inm,'抱0050時間',hs, '平均權重',np.mean([x[5] for x in A if x[5]>0]))
mo={}; 
for d,x in [(a[0],a[1]) for a in A]: mo[d[:7]]=x
m=list(mo.values()); r=np.diff([1]+m)/np.array([1]+m[:-1]); print('月勝率',np.mean(r>0),'最差月',r.min(),list(mo)[r.argmin()])
w=sorted([x['wR'] for x in t],reverse=True); print('前5筆佔',sum(w[:5])/sum(w))
# 散戶空 8年
z=R_['txS'][1]; print('散戶空 8 年',len(z),np.mean([x['wR'] for x in z]))
print('放空2天',len([p for p in R_['runs'] if p['exitDate']]))
