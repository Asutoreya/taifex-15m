"""12/28 晚上：夜盤單 22:57、23:03 兩輪＋隔天 08:33、08:38，各種延遲、缺資料、外資晚到。"""
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/ver/s1')
from simw import *
base=38000
def truth(mv,after=0,overnight=0):
    """15:00 起 14 小時：22:30 是 base，23:00 是 base+mv，之後慢慢走到 base+mv+after。"""
    return linpath(D('2026-12-28T15:00'),[(0,base-20),(450,base),(480,base+mv),(600,base+mv+after),(840,base+mv+after+overnight)],840)
ss=lambda now:[(D('2026-12-28T15:00'),D('2026-12-29T05:00')),(D('2026-12-29T08:45'),D('2026-12-29T13:45'))]
def mk(W,**k):
    j=json.load(open(W+'signals.json')); j['tx']['date']='2026-12-28'; j['foreign']['date']=k.get('fdate','2026-12-28'); j['etf']['date']=k.get('edate','2026-12-28'); json.dump(j,open(W+'signals.json','w'),ensure_ascii=False)
def one(tr,delay=0,head=0,fail=None,starts=('22:57:40','23:03:40'),cap='400000',morning=True,show=False,**k):
    os.environ['SWING_CAPITAL']=cap; W=world('night'); mk(W,**k); setfeed(Feed(tr,delay,head,ss,.3,fail)); sent.clear(); st=[]
    for s in starts:
        c=Clock(f'2026-12-28T{s}'); CLK[0]=c; r,o=quiet(night.run_entry,W,now=c,sleep=c.sleep); st.append((r['status'],r['at'],r.get('why','')[:60]) if r else ('None',o.strip()[:50]))
    if morning:       # 清晨 05:20 的更新：把夜盤存進 tx_15m.csv（只有開高低收欄位）
        rows=open(W+'tx_15m.csv').read().rstrip('\n').split('\n'); pad=rows[-1].split(',')[8:]
        for b in txalt.to_15m(tr): rows.append(','.join([b[0]]+[str(x) for x in b[1:6]]+['202701','night']+pad))
        open(W+'tx_15m.csv','w').write('\n'.join(rows)+'\n')
        for s in ('08:33:40','08:38:40'):
            c=Clock(f'2026-12-29T{s}'); CLK[0]=c; r,o=quiet(night.run_morning,W,now=c()); st.append(('提醒',r['morning']) if r else ('None',o.strip()[:40]))
    if show: [print('   推',a[0],a[1],'\n        '+a[2].replace('\n','\n        ')) for a in sent]
    return st,list(sent)
print('clock：12/28 晚上的時段',__import__('clock').night_in(D('2026-12-28T20:00')),' 夏令例 2027-03-15',__import__('clock').night_in(D('2027-03-15T20:00')))
print('\n# 往上 +300（門檻 212）'); print(one(truth(300,50,-80),show=True)[0])
print('\n# 往下 −300、夜裡反彈碰停損'); print(one(truth(-300,900,0),show=True)[0])
print('\n# 只動 +150'); print(one(truth(150))[0])
print('\n# 200 萬帳戶（大口數）'); print(one(truth(300),cap='2000000',show=True,morning=False)[0])
print('\n# 外資資料還沒到'); print(one(truth(300),fdate='2026-12-24'))
print('\n# 0050 收盤還沒到'); print(one(truth(300),edate='2026-12-24'))
for dl in (60,120,180,300,600,900): st,x=one(truth(300),delay=dl,morning=False); print(f'延遲 {dl} 秒',st,[(a[0][6:],a[1]) for a in x])
print('\n# 鉅亨網連不上'); print(one(truth(300),fail=lambda n:True,show=True,morning=False)[0])
