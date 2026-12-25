"""元旦（12/31 夜盤 → 1/4 早上的參考價）：鉅亨網知不知道 1/1 休市，結果差在哪；颱風假：夜盤單平倉提醒、隔天跳空單。"""
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/ver/s1')
from simw import *
NT=linpath(D('2026-12-31T15:00'),[(0,38000),(840,38200)],840); DY=linpath(D('2027-01-04T08:45'),[(0,38600),(75,38700),(300,38800)],300)
def ses(aware):
    def f(now):
        if now<D('2027-01-01T15:00'): return [(D('2026-12-31T15:00'),D('2027-01-01T05:00')),(D('2027-01-04T08:45'),D('2027-01-04T13:45')) if aware else (D('2027-01-01T08:45'),D('2027-01-01T13:45'))]
        return [(D('2026-12-31T15:00'),D('2027-01-01T05:00')) if aware else (D('2027-01-01T15:00'),D('2027-01-02T05:00')),(D('2027-01-04T08:45'),D('2027-01-04T13:45'))]
    return f
def off(url): raise OSError('官方還沒有')
for aware in(True,False):
    W=world('ny'); CLK[0]=Clock('2027-01-01T05:20'); fd=Feed(NT+DY,0,0,ses(aware)); setfeed(fd); st=json.load(open(W+'state.json'))
    for d in ('2026-12-28','2026-12-29','2026-12-30','2026-12-31'): st['done'][txalt.fname(d)]={'bars':76,'sessions':['day','night']}
    g=lambda url,timeout=30:fd(url) if 'cnyes' in url else off(url)
    log=txalt.fill(W+'bars',st['done'],CLK[0](),g); print('\n鉅亨網','知道' if aware else '不知道','1/1 休市：1/1 05:20 補存 →',log or '沒有存到')
    # 1/4 早上
    rows=open(W+'tx_15m.csv').read().rstrip('\n').split('\n'); pad=rows[-1].split(',')[8:]; rows.append(','.join(['2026-12-31 13:30']+['38000']*4+['1','202701','day']+pad))
    if log: 
        for b in txalt.read_day(W+'bars','2027-01-04')['night']: rows.append(','.join([b[0][0]]+[str(x) for x in b[0][1:]]+[b[1],'night']+pad))
    open(W+'tx_15m.csv','w').write('\n'.join(rows)+'\n'); j=json.load(open(W+'signals.json')); j['tx']['date']='2026-12-31'; json.dump(j,open(W+'signals.json','w'),ensure_ascii=False); sent.clear(); os.environ['SWING_CAPITAL']='400000'
    for s in('09:56:40','10:03:40'):
        c=Clock('2027-01-04T'+s); CLK[0]=c; r,_=quiet(gap10.run_entry,W,now=c,sleep=c.sleep); print('  1/4',s,r['status'],r.get('ref'),r.get('refSrc'),r.get('why','')[:50])
    print('  推播',[(a[0],a[1]) for a in sent])
print('\n颱風假：1/5（二）晚上做了夜盤單，1/6（三）臨時停止上班、休市，1/7（四）開盤')
W=world('ty'); json.dump({'date':'2027-01-05','status':'signal','dir':1,'entry':38000.,'atr':1416.2,'open':'22:30','t':'23:00'},open(W+'night.json','w')); sent.clear()
for t in('2027-01-06T08:33:40','2027-01-06T08:38:40','2027-01-07T08:33:40','2027-01-07T08:38:40'):
    CLK[0]=Clock(t); r,o=quiet(night.run_morning,W,now=CLK[0]()); print('  ',t,'→',(r or {}).get('morning') or o.strip()[:40])
print('   推播',[(a[0],a[1]) for a in sent]); j=json.load(open(W+'signals.json')); j['tx']['date']='2027-01-05'; json.dump(j,open(W+'signals.json','w'),ensure_ascii=False); sent.clear()
setfeed(Feed(linpath(D('2027-01-07T08:45'),[(0,39000),(75,39100),(300,39200)],300),0,0,lambda n:[(D('2027-01-06T15:00'),D('2027-01-07T05:00')),(D('2027-01-07T08:45'),D('2027-01-07T13:45'))]))
for s in('09:56:40','10:03:40'):
    c=Clock('2027-01-07T'+s); CLK[0]=c; r,_=quiet(gap10.run_entry,W,now=c,sleep=c.sleep); print('  1/7',s,r['status'],r['why'])
print('   推播',sent)
