"""抓不到行情時推的「自己看」：平常日、結算日（1/20）、颱風假當天；再加平倉提醒有沒有。"""
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/ver/s1')
from simw import *
ref=37988
def path(day,gap,hold):
    o=ref+gap; return linpath(D(day+'T08:45'),[(0,o),(30,o-hold*0.5),(75,o+hold),(300,o+hold*2)],300)
def world_for(day,prev,name='b'):
    """signals.json 的日期改成 prev，tx_15m.csv 補一段到 day 清晨的夜盤（價位照舊）。"""
    W=world(name); j=json.load(open(W+'signals.json')); j['tx']['date']=prev; json.dump(j,open(W+'signals.json','w'),ensure_ascii=False)
    if prev!='2026-12-24':
        rows=open(W+'tx_15m.csv').read().rstrip('\n').split('\n'); last=rows[-1].split(','); c=txalt.near(day,'night')
        n=(date.fromisoformat(prev)+timedelta(days=1)).isoformat()
        for t in (prev+' 13:30',): rows.append(','.join([t,'37988','37988','37988','37988','1',c,'day']+last[8:]))
        for t in (n+' 04:30',n+' 04:45'): rows.append(','.join([t,'37988','37988','37988','37988','1',c,'night']+last[8:]))
        open(W+'tx_15m.csv','w').write('\n'.join(rows)+'\n')
    return W
def go(day,prev,feed,nm,cap='400000'):
    os.environ['SWING_CAPITAL']=cap; W=world_for(day,prev); setfeed(feed); sent.clear(); print('\n#',nm)
    for s,f in (('09:56:40',gap10.run_entry),('10:03:40',gap10.run_entry),('13:22:40',gap10.run_exit),('13:37:40',gap10.run_exit),('13:40:40',gap10.run_exit)):
        c=Clock(f'{day}T{s}'); CLK[0]=c; r,o=quiet(f,W,now=c,sleep=c.sleep); print('  ',s,'→',(r or {}).get('status'),(r or {}).get('why','')[:70],'|',o.strip().split('\n')[-1][:60] if not r else '')
    for a in sent: print('   推',a[0],a[1],'\n        '+a[2].replace('\n','\n        '))
ss=lambda day,pn:(lambda now:[(D(pn+'T15:00'),D(pn+'T15:00')+timedelta(hours=14)),(D(day+'T08:45'),D(day+'T13:45'))])
bad=lambda now:True
go('2026-12-28','2026-12-24',Feed(path('2026-12-28',400,60),0,0,ss('2026-12-28','2026-12-25'),.3,bad),'12/28 鉅亨網整個連不上')
go('2027-01-20','2027-01-19',Feed(path('2027-01-20',400,60),0,0,ss('2027-01-20','2027-01-19')),'1/20 結算日，鉅亨網正常、期交所仍 403')
go('2027-01-21','2027-01-20',Feed(path('2027-01-21',400,60),0,0,ss('2027-01-21','2027-01-20')),'1/21 結算隔天')
