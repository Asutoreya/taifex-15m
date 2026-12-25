"""J1 主規則的進出場時間：台指做多進場／出場、放空進場／回補原本都是 08:45 開盤。如果前一晚後段（美開+90→05:00）大走勢會在早上修正，那『逆著要下單方向的大走勢』可以等到 10:00，『順著的』就馬上做。
用規則實際的單（2017/5～），和全部日子的平均。單位 ATR；正＝比 08:45 好。"""
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/prop')
from h1 import *
import json
L=(nC[:,-1]-nC[a,u+89])/PA; y=(dC[:,74]-day_o)/PA; y1=(dC[:,59]-day_o)/PA
T=[]
for fn in ('trades_old.json','trades_new.json'):
    d=json.load(open(PK+fn)); 
    for k,sd in (('txL',1),('txS',-1),('runs',-1)):
        v=d.get(k); 
        if v is None: continue
        v=v[1]+([v[0]] if v[0] else []) if isinstance(v,(list,tuple)) and len(v)==2 and isinstance(v[1],list) else v
        for t in v:
            if not isinstance(t,dict): continue
            e,x=t.get('entryDate'),t.get('exitDate'); why=t.get('why','') or ''
            if e in DIX: T.append((DIX[e],sd,k,'進場',''))
            if x and x in DIX: T.append((DIX[x],-sd,k,'出場',why))
T=pd.DataFrame(T,columns=['i','side','k','act','why']).drop_duplicates(['i','side','k','act']); T['L']=L[T.i]; T['y']=y[T.i]; T['y1']=y1[T.i]; T['d']=[DATES[i] for i in T.i]; T=T[(T.d>='2017-05-16')]
print(T.groupby(['k','act']).size().to_string()); print(T.why.str[:14].value_counts().head(12).to_string())
T['open']=~T.why.str.contains('停損')      # 停損出場多半在盤中，不是 08:45
q=T[T.open&T.y.notna()&T.L.notna()]; g=-q.side*q.y      # 要買（side=+1）：10:00 比 08:45 低才好 → 改善＝−side×(10:00−08:45)
for lab,m in (('全部 08:45 的單',q.y==q.y),('前晚後段走勢 和要下單的方向 相同（追高買、追低賣）>.4',(np.sign(q.L)==q.side)&(q.L.abs()>.4)),('>.3',(np.sign(q.L)==q.side)&(q.L.abs()>.3)),('>.2',(np.sign(q.L)==q.side)&(q.L.abs()>.2)),('相反 >.4（應該馬上做）',(np.sign(q.L)==-q.side)&(q.L.abs()>.4)),('相反 >.2',(np.sign(q.L)==-q.side)&(q.L.abs()>.2)),('其他（≤.4）',q.L.abs()<=.4)):
    z=g[m]; print(lab.ljust(34),'n%3d 等到 10:00 的改善 %+.3f ATR t%.1f，變好 %.0f%%'%(len(z),z.mean(),tstat(z.values),(z>0).mean()*100),'｜只看台指做多',f((g[m&(q.k=='txL')]).values),'｜做多進場',f(g[m&(q.k=='txL')&(q.act=='進場')].values),'出場',f(g[m&(q.k=='txL')&(q.act=='出場')].values))
print('全部日子：後段走勢 >.4 且方向相同 → 等到 10:00 的改善（買賣對稱）',f(np.where((abs(L)>.4)&ok,-np.sign(L)*y,np.nan)),'季線上',f(np.where((abs(L)>.4)&ok&UP,-np.sign(L)*y,np.nan)))
