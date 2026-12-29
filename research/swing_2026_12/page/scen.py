from shot import *
import re
sys.path.insert(0,HERE+'/../../../tools')
REAL=copy.deepcopy(S); BD=[b[0] for b in S['txBars']]; B0,B1,B2=BD[-1],BD[-2],BD[-3]; NX=__import__('mktdays').next_day(B0)+'T10:30:00+08:00'; ND=NX[:10]; C0=S['tx']['close']; A0=S['tx']['atr']
S['postShort']=None; S['foreign']['z']=.3   # 其他情境一律從「規則空手」開始
D=lambda **k:{**copy.deepcopy(S),**k}
def mod(f):
    s=copy.deepcopy(S); f(s); return s
P=lambda cap=400000,us=0,**m:{"caps":{"TW":cap,"US":us},"myPos":({"dir":1,"mul":10,"qty":1,"etf":0,"mode":"half","px":39000,"date":B2,**m} if m else None)}
def pend(act,why,sysn='txLong',sd=B0):
    def f(s): s['systems'][sysn]['pending']={'action':act,'why':why,'signalDate':sd}; s['systems'][sysn]['status']=act
    return f
def z(v):
    def f(s): s['foreign']['z']=v
    return f
def bars(c,h=None,l=None):
    def f(s): s['tx']['close']=c; s['txBars'][-1]=[s['txBars'][-1][0],h or c+100,l or c-100,c,s['txBars'][-1][4]]
    return f
def slv(**k):
    def f(s): s['sleeves']['tw'].update(k); s['etf'].update(above=True,gap=3.2,close=104.7)
    return f
def both(*fs):
    def f(s): [g(s) for g in fs]
    return f
ps=lambda **k:(lambda s:s.update(postShort={'entryDate':B0,'entry':39700.0,'stop':43000.0,'nightStop':43900.0,'close':C0,'pct':1.9,'cut':False,'day1':{'date':B0,'chg':-820,'line':1617,'k':-.25},**k}))
def fd(d,chg,line=1617):   # 進場日的外資單日變化；chg=None＝還沒到
    def f(s): s['foreignDay']['rows']=[r for r in s['foreignDay']['rows'] if r[0]!=d]+([[d,chg,line,int(chg>line)]] if chg is not None else [])
    return f
po=lambda d,px=39700,**m:P(dir=-1,mode='post2',px=px,date=d,**m)
B4=BD[-6]
import datetime as _dt
def rn(z_,fin=True,k=2):
    sat=(_dt.date.fromisoformat(B0)+_dt.timedelta(days=k)).isoformat(); act=(_dt.date.fromisoformat(B0)+_dt.timedelta(days=k+2)).isoformat()
    return lambda s:s['retail'].update(next={'report':B2,'z':z_,'useAt':sat,'final':fin,'act':act,'actTw':act})
def l8(on=True,dd=-.162,spans=None): return lambda s:s.update(lev8={**S['lev8'],'on':on,'dd':dd,'spans':spans if spans is not None else [[B4,None]],'low':min(dd,-.171),'lowDate':B1,'peakDate':'2026-10-15'})
W='外資期貨 z +1.62 ≥ +1.5'; X='<img src=x onerror=alert(1)>'
SC=[('空手沒訊號',None,P()),('做多全倉 40萬，手上有0050',both(pend('enter',W),slv(held=.4,had=True,action='sell')),P()),('做多半倉 10萬',pend('enter',W+'；費半弱，口數減半'),P(cap=100000)),('做多 300萬',pend('enter',W),P(cap=3000000)),('做多 1萬',pend('enter',W),P(cap=10000)),
('外資轉空 有正2',z(-1.62),P(etf=80000,mode='full')),('碰停損',bars(33500,36000,33000),P(px=39000)),('接近停損',bars(33800,36000,33400),P(px=39000)),('外資接近出場',z(-1.2),P(px=39000)),
('補到全倉',both(bars(43500,43800,42000)),P(px=39000)),('補口數',bars(44500,44800,43000),P(mode='full',cap=640000,px=39000,etf=30000)),('補滿後等補口數',bars(40500,40800,39000),P(mode='full',cap=300000,px=39000)),('全倉、等補口數',None,P(mode='full',cap=250000)),('自己的單',None,P(mode='own',mul=50,qty=2)),('只有正2',None,P(qty=0,etf=160000)),
('放空 第1天 外資大量回補',fd(B0,2244),po(B0)),('放空 第1天 沒大量回補',fd(B0,-820),po(B0)),('放空 第1天 剛好等於門檻',fd(B0,1617),po(B0)),('放空 第1天 外資資料沒到',fd(B0,None),po(B0)),('放空 第2天 到期',fd(B1,-820),po(B1)),('放空 大量回補但多抱了1天',fd(B1,2244),po(B1)),('放空 碰停損',both(fd(B0,2244),bars(43500,43600,39000)),po(B0)),('放空 1天 又做多',both(fd(B0,2244),pend('enter',W)),po(B0)),
('規則放空 外資大量回補',ps(status='cover',cut=True,day1={'date':B0,'chg':2244,'line':1617,'k':.69}),P()),('規則放空 抱第2天',ps(status='hold',daysLeft=1),P()),('規則放空 資料沒到',ps(status='hold',daysLeft=1,day1=None),P()),('規則放空 2天到期',ps(status='cover',entryDate=B1),P()),('舊資料格式',lambda s:(s.pop('foreignDay'),s.pop('postCutK'),s.update(postShort={'status':'hold','entryDate':B0,'entry':39700.0,'stop':43000.0,'nightStop':43900.0,'close':C0,'pct':1.9,'daysLeft':1})),po(B0)),('空單 又做多',pend('enter',W),P(dir=-1,mode='retail',px=39000,date=B2)),('散戶空單抱著',None,P(dir=-1,mode='retail',px=39000,date=B2)),('散戶空單 z轉多',z(1.7),P(dir=-1,mode='own',px=39000,date=B2)),
('規則放空待命',ps(status='pending',entry=None,entryDate=None,stopDist=3642),P()),('散戶放空',pend('enter','美國散戶 z +1.70 ≥ +1.5（散戶大買）且台指在季線下','txShort',B1),P()),('規則有多單我空手',lambda s:s['systems']['txLong'].update(pos={'entryDate':B1,'entry':36500.0,'atr0':1880.0,'stop':33100,'ext':38575,'size':.5}),P()),('跟規則同日進場',lambda s:s['systems']['txLong'].update(pos={'entryDate':B1,'entry':36500.0,'atr0':1880.0,'stop':33100,'ext':38575,'size':.5}),P(px=36510,date=B1)),
('買0050',slv(want=True,action='buy',weight=.21,weightIf=.21,why='0050 在季線上（+3.2%）'),P()),('調0050',slv(want=True,action='adjust',held=.5,weight=.21,why='台指波動變大：50% → 21%'),P()),('抱0050',slv(want=True,action='hold',held=.25,weight=.25,why='x'),P()),('賣0050',slv(action='sell',held=.5,why='0050 在季線下（-0.5%）'),P()),
('接近訊號',lambda s:s['systems']['txLong'].update(near=['外資 z +1.21，接近進場線 +1.5']),P()),('美國帳戶買',pend('enter',W,'soxLong'),P(us=300000)),('美國帳戶抱',lambda s:s['systems']['soxLong'].update(pos={'entryDate':'2026-12-10','entry':9000.0,'stop':8300.0,'atr0':500}),P(us=300000)),
('濾網擋住',lambda s:s['usFilter'].update(spx20=-.061,skip=True),P()),('惡意文字',both(pend('enter',X),lambda s:s['systems']['txLong'].update(near=[X])),P()),('美國買EWT',lambda s:s['sleeves']['us'].update(action='buy',weight=.21,why='0050 在季線上（+3.2%）'),P(us=300000,px=39000)),('剛進場沒有K線',None,P(date=ND,px=38600)),
('真實狀態 現在 空手',lambda s:s.update(copy.deepcopy(REAL)),P()),('真實狀態 現在 有跟這筆空單',lambda s:s.update(copy.deepcopy(REAL)),po(B0,px=39713)),('開盤後 規則回補了',lambda s:s.update(copy.deepcopy(REAL)),P()),('開盤後 規則進場了',pend('enter',W),P()),('開盤前 規則要進場',pend('enter',W),P()),('開盤後 多單賣出反手放空',both(ps(status='pending',entry=None,entryDate=None,stopDist=3090,nightStop=None,stop=None,day1=None),lambda s:s['systems']['txLong'].update(pos={'entryDate':B2,'entry':38800.0,'atr0':1880.0,'stop':35000,'ext':39965,'size':.5},pending={'action':'exit','why':'外資期貨 z -1.70 ≤ −1.5','signalDate':B0})),P()),
('休市前一晚 規則要進場',pend('enter',W),P()),('休市前一晚 美國帳戶',pend('enter',W,'soxLong'),P(us=300000)),('散戶預估 過門檻',rn(-1.59),P()),('散戶預估 過門檻 有美國帳戶',rn(-1.59),P(us=300000)),('散戶預估 平常週 沒過',rn(-.8,False),P()),('散戶預估 大買',rn(1.7,False),P()),('散戶預估 過期',rn(-1.59,True,-40),P()),
('打8折 空手',l8(),P()),('打8折 要做多半倉 40萬',both(l8(),pend('enter',W+'；費半弱，口數減半')),P()),('打8折 要做多 300萬',both(l8(),pend('enter',W)),P(cap=3000000)),('打8折 放空待命',both(l8(),ps(status='pending',entry=None,entryDate=None,stopDist=3090)),P(cap=1000000)),('打8折 散戶放空',both(l8(),pend('enter','美國散戶 z +1.70 ≥ +1.5（散戶大買）且台指在季線下','txShort',B1)),P(cap=3000000)),
('8折時進場的全倉單',l8(False,-.03,[[B4,B0]]),P(mode='full',cap=1000000,px=36800,qty=4)),('同一張單 正常時進場',l8(False,-.03,[]),P(mode='full',cap=1000000,px=36800,qty=4)),('打8折 跌超過25%',l8(True,-.272,[[B4,None]]),P()),('沒有lev8的舊資料',lambda s:s.pop('lev8',None),P()),
('規則放空待命 看空手多單',both(ps(status='pending',entry=None,entryDate=None,stopDist=3090),z(-2.3)),P(mode='full',px=39000))]
# 空手時的當沖單（gap10）：每種狀態的時間不一樣
def gp(**k):
    def f(s):
        G=s['gap10']
        for a,b in k.items():
            o=G; q=a.split('__')
            for x in q[:-1]: o=o[x]
            o[q[-1]]=b
    return f
GT=dict(gap=-520,thr=289,open=38100.,ref=38620.,p10=37900.,why=''); G1={**GT,'d':'2026-12-28','dir':1,'entry':38810.,'exit':39230,'how':'13:44','pts':420,'r':.284,'exitS':39230,'howS':'13:44','ptsS':420,'rS':.284}; G2={**GT,'d':'2026-12-29','dir':-1,'entry':37890.,'exit':38973,'how':'停損','pts':-1083,'r':-.757,'exitS':38612,'howS':'停損','ptsS':-722,'rS':-.507}
NOG=dict(next__ref=None,next__up=None,next__dn=None); GNOW={}
for n_,f_,p_,t_ in [('當沖 早上還沒10點',gp(next__date='2026-12-24'),P(),'2026-12-24T07:30'),('當沖 前一晚還沒有夜盤收盤',gp(next__date='2026-12-28',**NOG),P(),'2026-12-24T20:00'),('當沖 規則有部位',gp(next__date='2026-12-28',next__busy='規則今天有外資轉空後的空單'),P(),'2026-12-24T20:00'),
 ('當沖 今天檢查過了',gp(next__date='2026-12-24'),P(),'2026-12-24T10:31'),('當沖 有成績 100萬',gp(next__date='2026-12-30',last=G2,trades=S['gap10']['trades'][-6:]+[G1,G2],stats=dict(n=2,wins=1,cum=-.47,dd=-.76,maxDD=-.76,line=-5,stop=False)),P(cap=1000000),'2026-12-29T20:00'),
 ('當沖 停用',gp(next__date='2026-12-30',last=G2,stats=dict(n=30,wins=11,cum=-3.1,dd=-5.2,maxDD=-5.2,line=-5,stop=True)),P(),'2026-12-29T20:00'),('當沖 帳戶太小 20萬',gp(next__date='2026-12-24'),P(cap=200000),'2026-12-24T07:30'),('當沖 自己有部位',gp(next__date='2026-12-24'),P(px=38000,mode='own'),'2026-12-24T07:30'),
 ('當沖 結算日 300萬',gp(next__date='2027-01-20',next__settle=True),P(cap=3000000),'2027-01-20T07:30'),('當沖 資料舊了',gp(next__date='2026-12-24'),P(),'2026-12-28T09:00'),('當沖 沒有gap10的舊資料',lambda s:s.pop('gap10',None),P(),'2026-12-24T07:30')]:
    SC.append((n_,f_,p_)); GNOW[n_]=t_+':00+08:00'
# 小帳戶倍數（2026/12/25 起進場的單；帳戶低於 100 萬）
off=lambda p:{**p,'noSmall':True}
def rl(**k):   # 規則抱著多單：標準和小帳戶的實際槓桿不同
    return lambda s:s['systems']['txLong'].update(pos={'entryDate':B2,'entry':38000.,'stop':35200,'atr0':1400,'size':1.0},status='hold',lev={'eff':1.95,'target':2.04,'full':2.04,'small':{'eff':2.9,'target':3.05,'full':3.05}},**k)
SC+=[('小帳戶 99.9999萬 要做多',pend('enter',W),P(cap=999999)),('小帳戶 剛好100萬 要做多',pend('enter',W),P(cap=1000000)),('小帳戶 關掉開關',pend('enter',W),off(P())),('小帳戶 VIX加大 45萬',pend('enter',W+'；VIX 26.1 ≥ 25、台指在季線上，槓桿 ×1.5'),P(cap=450000)),
 ('小帳戶 8折 要做多',both(l8(),pend('enter',W)),P(cap=450000)),('小帳戶 沒有small的舊資料',both(pend('enter',W),lambda s:s.pop('small',None)),P()),('小帳戶 規則抱多單',rl(),P()),('小帳戶 規則抱多單 100萬',rl(),P(cap=1000000)),('小帳戶 規則抱多單 舊資料沒有small',both(rl(),lambda s:s['systems']['txLong']['lev'].pop('small')),P()),
 ('小帳戶 自己的單 標準進場',None,P(cap=450000,mode='full',px=37000,qty=2)),('小帳戶 自己的單 tk1.5',None,P(cap=450000,mode='full',px=37000,qty=3,etf=100000,tk=1.5)),('小帳戶 自己的單 tk1.5 漲過100萬',bars(41500,41800,40500),P(cap=1010000,mode='full',px=38000,qty=6,etf=80000,tk=1.5)),
 ('小帳戶 自己的單 半倉補滿 tk1.5',bars(43500,43800,42000),P(cap=520000,px=39000,tk=1.5)),('小帳戶 自己的單 3.6倍不算超過',None,P(cap=400000,mode='full',px=37000,qty=3,etf=130000,tk=1.5)),('小帳戶 自己的單 3.6倍 標準就超過',None,P(cap=400000,mode='full',px=37000,qty=3,etf=130000)),
 ('小帳戶 外資轉空 有多單 45萬',z(-1.62),P(cap=450000,mode='full',px=37000,qty=3,tk=1.5))]
# 行情差（0.8 倍，正式規則）＋小帳戶、暫停線（2026/12/25）
def acc(dd,sm,lv='ok',ls='ok'):
    def f(s):
        t=s['systems']['txLong']['track']; s['ruleAccount'].update(dd=dd); s['ruleAccount']['small'].update(dd=sm); t.update(level=lv,text='標準倍數的說明' if lv!='ok' else '正常，照規則做'); t['acct'].update(dd=dd); t['small'].update(level=ls,text='1.5 倍的說明' if ls!='ok' else '正常，照規則做'); t['small']['acct'].update(dd=sm)
    return f
SC+=[('行情差 小帳戶要做多 折',both(l8(),pend('enter',W)),P(cap=450000)),('行情差 關掉小帳戶倍數 折',both(l8(),pend('enter',W)),off(P(cap=450000))),('行情差時進場的單 小帳戶 折',l8(True,-.16,[[B4,None]]),P(cap=450000,mode='full',px=36800,qty=2,tk=1.5)),
 ('暫停線 1.5倍要檢查 折',acc(-.21,-.31,'ok','check'),P(cap=450000)),('暫停線 1.5倍暫停 折',acc(-.28,-.36,'check','stop'),P(cap=450000)),('暫停線 標準倍數看標準 折',acc(-.28,-.36,'check','stop'),P(cap=1500000)),('暫停線 關掉小帳戶倍數 折',acc(-.28,-.36,'check','stop'),off(P(cap=450000)))]
# 空手時的夜盤單（night）
def nt(**k):
    def f(s):
        s['tx']['date']=k.pop('date',ND) if 'date' in k else ND; d=s['tx']['date']; s['foreign']['date']=d; s['etf']['date']=d; s['night']['next'].update(date=d,kind='',why='')
        for a,b in k.items():
            o=s['night']; q=a.split('__')
            for x in q[:-1]: o=o[x]
            o[q[-1]]=b
    return f
TU=__import__('mktdays').next_day(ND); Lr={'d':ND,'dir':1,'move':310,'thr':212,'p0':38000.,'p1':38310.,'entry':38315.,'exit':38800,'how':'08:45','pts':485,'r':.33,'why':''}
for n_,f_,p_,t_ in [('夜盤 今晚要看',nt(),P(cap=450000),ND+'T20:00'),('夜盤 23點檢查過 沒訊號',nt(push={'date':ND,'status':'none','why':'x','at':'23:00'}),P(),ND+'T23:20'),('夜盤 有單 隔天早上',nt(push={'date':ND,'status':'signal','dir':1,'entry':38315.,'at':'23:00'},last={**Lr,'exit':None,'how':None,'pts':None,'r':None}),P(),TU+'T07:30'),
 ('夜盤 有單 隔天開盤後',nt(push={'date':ND,'status':'signal','dir':1,'entry':38315.,'at':'23:00'}),P(),TU+'T10:00'),('夜盤 規則有部位',nt(next__kind='busy',next__why='規則明天抱 0050'),P(),ND+'T20:00'),('夜盤 資料沒到',nt(next__kind='nodata',next__why='今天的外資資料還沒到'),P(),ND+'T17:00'),('夜盤 連假當天看',lambda s:None,P(),'2026-12-25T12:00'),
 ('夜盤 有成績 200萬',nt(last=Lr,trades=[Lr],stats=dict(n=1,wins=1,cum=.33,dd=0.,maxDD=0.,line=-5,stop=False)),P(cap=2000000),ND+'T20:00'),('夜盤 停用',nt(stats=dict(n=20,wins=7,cum=-4.,dd=-5.1,maxDD=-5.1,line=-5,stop=True)),P(),ND+'T20:00'),('夜盤 帳戶太小 20萬',nt(),P(cap=200000),ND+'T20:00'),('夜盤 自己有部位',nt(),P(px=38000,mode='own'),ND+'T20:00'),('夜盤 沒有night的舊資料',lambda s:s.pop('night',None),P(),ND+'T20:00')]:
    SC.append((n_,f_,p_)); GNOW[n_]=t_+':00+08:00'
# 100 萬以上分三份、避險三腳（spread）
def sp(a=None,b=None,**k):
    def f(s):
        T=s['spread']['thirds']; [t.update(date=s['tx']['date'],pending=None,post=None,long=None,etf={'action':'cash','held':0.,'weight':0.}) for t in T]; T[0].update(a or {}); T[1].update(b or {})
    return f
LG=dict(entryDate=B2,entry=38000,stop=36500,size=1.0,eff=2.0,target=2.4,eq=1.08)
SC+=[('三份 都空手 150萬',sp(),P(cap=1500000)),('三份 4天要做多 6天出場反手',sp(dict(pending={'action':'enter','why':W}),dict(long=LG,pending={'action':'exit','why':'x'},post={'status':'pending','stopDist':2832})),P(cap=1500000)),('三份 抱著和補口數',sp(dict(long=LG),dict(long=LG,pending={'action':'add','why':'x'})),P(cap=3000000)),('三份 買0050',sp(dict(etf={'action':'buy','held':0.,'weight':.27})),P(cap=1200000)),('三份 5天那份要做多 300萬',both(sp(),pend('enter',W)),P(cap=3000000)),('三份 沒有spread的舊資料',lambda s:s.pop('spread',None),P(cap=1500000))]
SC+=[('0050 調整但口數沒變',slv(want=True,action='adjust',held=.27,weight=.21,why='台指波動變大：27% → 21%'),P(cap=450000))]
# 外資連買加大（boost，2026/12/30 起）
def bs(now=8.1,hits=None,date=None):
    return lambda s:s.update(boost={'n':5,'sum':7.5,'k':1.5,'min':1.02,'from':'2026-12-30','date':date or s['tx']['date'],'now':now,'hits':hits if hits is not None else [s['tx']['date']] if now and now>=7.5 else []})
def pb(why=W): return lambda s:(pend('enter',why+'；外資期貨 z 最近 5 天加總 +8.10 ≥ +7.5 → 加到 1.5 倍')(s),s['systems']['txLong']['pending'].update(boost=True))
def rb(act='boost',**b): return lambda s:s['systems']['txLong'].update(pos={'entryDate':B2,'entry':38000.,'stop':35200,'atr0':1400,'size':.5},status=act,lev={'eff':1.02,'target':1.02,'full':2.04,'boost':None,'small':{'eff':1.5,'target':1.5,'full':3.05,'boost':None},**b},pending=act and {'action':act,'why':'x','signalDate':B0,'boost':True})
SC+=[('連買 空手 沒到',bs(-2.57),P()),('連買 空手 資料沒到',bs(None),P()),('連買 要做多半倉 40萬',both(bs(),pb(W+'；費半弱，口數減半')),P()),('連買 要做多全倉 150萬',both(bs(),pb()),P(cap=1500000)),('連買 要做多全倉 40萬',both(bs(),pb()),P()),('連買 要做多 行情差',both(bs(),l8(),pb(W+'；費半弱，口數減半')),P(cap=1500000)),
 ('連買 抱半倉 還沒到',bs(4.2),P(cap=450000,px=37000,qty=2,tk=1.5)),('連買 抱半倉 快到了',bs(6.3),P(cap=1500000,px=37000,qty=4)),('連買 抱半倉 到了 45萬',bs(),P(cap=450000,px=37000,qty=2,tk=1.5)),('連買 抱半倉 到了 150萬',bs(),P(cap=1500000,px=37000,qty=5)),('連買 抱全倉 到了 150萬',bs(),P(cap=1500000,mode='full',px=37000,qty=8,etf=100000)),('連買 抱全倉 已在上限',bs(),P(cap=1500000,mode='full',px=37000,qty=12)),
 ('連買 昨天到過 沒再加',bs(8.3,[B1,B0]),P(cap=1500000,px=37000,qty=5)),('連買 進場前就到過',bs(5.1,[B4]),P(cap=1500000,px=37000,qty=5)),('連買 訊號日到 今天進場',bs(7.9,[B1]),P(cap=1500000,px=37000,qty=7,date=B0)),('連買 已經加過 當天不再提醒',bs(),P(cap=1500000,px=37000,qty=7,bo=B0)),
 ('連買 同一天補到全倉',both(bs(),bars(43500,43800,42000)),P(cap=1500000,px=39000,qty=4)),('連買 同一天補口數',both(bs(),bars(44500,44800,43000)),P(mode='full',cap=640000,px=39000,etf=30000)),('連買 加過以後補到全倉',both(bs(3.,[B1]),bars(43500,43800,42000)),P(cap=1500000,px=39000,qty=8)),('連買 外資轉空',both(bs(),z(-1.62)),P(px=39000)),('連買 自己的單',bs(),P(mode='own')),('連買 空單',bs(),P(dir=-1,mode='own')),('連買 8折時進場 150萬',both(bs(),l8(False,-.03,[[B4,B0]])),P(cap=1500000,px=37000,qty=4)),('連買 剛進場沒有K線',bs(8.,[B0]),P(date=ND,px=38600)),
 ('連買 規則明天加大',both(bs(),rb()),P()),('連買 規則明天補倉再加大',both(bs(),rb('topup')),P()),('連買 規則加過了',both(bs(8.,[B1,B0]),rb(None,boost={'date':B1,'px':1,'from':1.,'to':1.5},small={'eff':2.2,'target':1.5,'full':3.05,'boost':{'date':B1,'full':True}})),P()),('連買 規則抱單 還沒到',both(bs(2.),rb(None)),P(cap=1500000)),('連買 開盤後 規則加大了',both(bs(),rb()),P())]
async def main2():
    async with async_playwright() as pw:
        b=await pw.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
        for i,(n,f,pr) in enumerate(SC):
            s=mod(f) if f else S
            p=await page(b,world(s,pr),w=360,now=GNOW[n] if n in GNOW else NX if '現在' in n or '開盤後' in n else ND+'T07:30:00+08:00' if '開盤前' in n else None)
            t=await p.evaluate("""()=>({lv:hero.dataset.lv,h:vHead.textContent,s:vSub.textContent,st:[...document.querySelectorAll('#vSteps li')].map(x=>x.innerText.replace(/\\n/g,' | ')),r:[...document.querySelectorAll('#pos .rules li')].map(x=>x.innerText.replace(/\\n/g,' | ')),pnl:document.querySelector('#pos .big')?.textContent,sub:[...document.querySelectorAll('#pos>p')].map(x=>x.textContent).join(' ／ '),box:document.querySelector('#sig .box')?.innerText.replace(/\\n/g,' | '),us:usToday.hidden?'':usBox.innerText.replace(/\\n/g,' | '),img:document.querySelectorAll('img').length,mk:document.querySelector('#mkBox>div').innerText.replace(/\\n/g,' | ')})""")
            st0=await p.evaluate("document.getElementById('stale').hidden?'':document.getElementById('stale').textContent")
            print(f"\n### {n} [{t['lv']}] {t['h']}\n   {t['s']}"); [print('   步驟',x) for x in t['st']]; st0 and print('   提示',st0)
            if t['r']: print('   部位',t['sub'],t['pnl']); [print('     -',x) for x in t['r']]
            if '散戶預估' in n or '真實' in n: print('   散戶',await p.evaluate("[...document.querySelectorAll('#dRet .x,#dRet .box')].map(x=>x.innerText).join(' ／ ').replace(/\\n/g,' | ')+' ｜｜ '+[...document.querySelectorAll('#secMk li')].map(x=>x.innerText).filter(x=>/散戶/.test(x)).join(' ').replace(/\\n/g,' | ')+' ｜｜ '+(usToday.hidden?'':document.querySelector('#usBox').innerText.replace(/\\n/g,' | '))"))
            if '折' in n or 'lev8' in n: print('   倍數',await p.evaluate("[...document.querySelectorAll('#plan>*')].slice(0,3).map(x=>x.innerText.split('\\n').slice(0,3).join(' ')).join(' ／ ')+' ｜｜ '+[...document.querySelectorAll('#plan li')].slice(0,5).map(x=>x.innerText.split('\\n').slice(0,2).join(' ')).join(' ／ ')+' ｜｜ '+(document.querySelector('#l8')?.innerText||'沒有').replace(/\\n/g,' | ')+' ｜｜ '+(document.querySelector('#l8s')?.innerText||'沒有暫停線').replace(/\\n/g,' | ')"))
            if '小帳戶' in n: print('   小帳戶',await p.evaluate("(document.querySelector('#plan .sw label')?.innerText||document.querySelector('#plan>p')?.innerText||'—').replace(/\\n/g,' | ')+' ｜｜ '+[...document.querySelectorAll('#plan li')].slice(0,5).map(x=>x.innerText.split('\\n').slice(0,2).join(' ')).join(' ／ ')+' ｜｜ '+jpWho.textContent+' ｜｜ '+[...document.querySelectorAll('#evBox p')].slice(0,2).map(x=>x.innerText).join(' ')"))
            if '規則' in n or '真實' in n: print('   放空欄',await p.evaluate("[...document.querySelectorAll('#plan li')].map(x=>x.innerText.split('\\n').slice(0,2).join(' ')).join(' ／ ')"))
            if n in('濾網擋住','空手沒訊號'): print('   ',t['box'])
            if '規則' in n or '真實' in n or n=='舊資料格式': print('   規則部位',t['mk'])
            if t['us']: print('   美國',t['us'])
            if n in GNOW and '夜盤' not in n: print('   當沖',await p.evaluate("secGap.hidden?'沒有這張卡':gapBox.innerText.replace(/\\s*\\n\\s*/g,' | ')"))
            if '夜盤' in n: print('   夜盤',await p.evaluate("secNight.hidden?'沒有這張卡':nightBox.innerText.replace(/\\s*\\n\\s*/g,' | ')"))
            if '三份' in n: print('   三份',await p.evaluate("(secSp.hidden?'沒有這張卡':spBox.innerText.replace(/\\s*\\n\\s*/g,' | '))+' ｜｜ '+plan.innerText.replace(/\\s*\\n\\s*/g,' | ').slice(0,260)"))
            o=await over(p)
            if o or p.errs or t['img']: print('   !!!',o,p.errs,t['img'])
            await p.screenshot(path=f'/tmp/s{i:02d}.png'); await p.context.close()
        await b.close()
if __name__=='__main__': asyncio.run(main2())
