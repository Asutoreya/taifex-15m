"""逐日重播：每天收盤後（17:00）和隔天清晨（05:20）用『當時拿得到的資料』跑正式的 signals.py＋swing.py，
再和『最後一天一次跑完』的結果比：進出場、停損、槓桿、行情差、0050、當沖單和夜盤單能不能做，全部要一樣（沒有偷看、兩支程式一致、推播沒漏）。
用法：python replay.py RULE_START END 資金"""
import sys,os,json,csv,shutil,datetime as dt,bisect,pickle,numpy as np,pandas as pd
REPO='/home/claude/taifex-15m'; sys.path.insert(0,REPO+'/tools'); sys.path.insert(0,REPO)
import signals as S,swing,usmkt,mktdays,night,gap10,foreign,opt_foreign,spread
A0,END,CAP=sys.argv[1],sys.argv[2],sys.argv[3]; os.environ['SWING_CAPITAL']=CAP; os.environ['SWING_SMALL']='1'
if len(sys.argv)>4: swing.SMALL_FROM='2000-01-01'
W='/tmp/replay_'+A0+'_'+CAP; shutil.rmtree(W,ignore_errors=True); os.makedirs(W)
z=np.load('/home/claude/work/tech/tx1m.npz',allow_pickle=True); dates=[str(x) for x in z['dates']]
D=pd.DataFrame({k:z[k] for k in('day','ses','key','o','h','l','c','raw')}); cn=z['cn']; i0=bisect.bisect_left(dates,A0)-60; D=D[D.day>=i0].copy(); D['f']=D.raw/D.c
for k in 'ohlc': D[k]=(D[k]*D.f).round()
D['b']=((D.key-1)//15)*15; G=D.groupby(['day','ses','b'],sort=True).agg(o=('o','first'),h=('h','max'),l=('l','min'),c=('c','last')).reset_index(); R15=[]
for r in G.itertuples():
    d=dates[r.day]
    if r.ses==0: p=dt.datetime.fromisoformat(dates[r.day-1]); t=p+dt.timedelta(minutes=int(r.b)+1440) if r.b<0 else p+dt.timedelta(days=1,minutes=int(r.b))
    else: t=dt.datetime.fromisoformat(d)+dt.timedelta(minutes=int(r.b))
    R15.append([t.strftime('%Y-%m-%d %H:%M'),r.o,r.h,r.l,r.c,1,str(cn[r.day]),'day' if r.ses else 'night'])
R15.sort(key=lambda r:r[0]); T15=[r[0] for r in R15]
def rd(p,k='time'):
    out={}
    if os.path.exists(p):
        for r in csv.DictReader(open(p)): out[r[k]]=r
    return out
TX=rd(REPO+'/data/hist/tx_1d.csv'); TX.update(rd(REPO+'/data/tx_1d.csv')); TX={d:[r['open'],r['high'],r['low'],r['close']] for d,r in TX.items()}
for r in G[G.ses==1].groupby('day').agg(o=('o','first'),h=('h','max'),l=('l','min'),c=('c','last')).itertuples(): TX[dates[r.Index]]=[r.o,r.h,r.l,r.c]
US={}
sys.path.insert(0,'/home/claude/rs/research/swing_2026_12')
cwd=os.getcwd(); import data as RD; os.chdir(cwd); US={'spx':RD.SPX,'sox':RD.SOX,'vix':RD.VIX}
E50={d:(v[3],v[3]) for d,v in RD.etf_yahoo('0050').items()}
FR,OR=foreign.load(REPO+'/data/foreign.csv'),opt_foreign.load(REPO+'/data/opt_foreign.csv'); CF={}; CF.update(S.seed_cftc(REPO+'/data')); CF.update(S.load_cftc(REPO+'/data/cftc_nq.csv')); SEEN=S.load_seen(REPO+'/data/cftc_nq.csv')
TWD=set(dates); USD=set(US['spx']); LASTTW=dates[-1]
_o=mktdays.is_open
def is_open(d,mk='TW'):
    if mk=='TW': return d in TWD if d<=LASTTW else _o(d,mk)
    return d in USD if d<=max(USD) else _o(d,mk)
mktdays.is_open=is_open
S.RULE_START=A0; S.LIVE_START=A0; night.START=gap10.START=A0
sent=[]; now=[None]
swing.send=lambda t,m,p=3:(sent.append((now[0].strftime('%m-%d %H:%M'),t,m)) or True,'ok')
S.now_tpe=lambda:now[0].replace(tzinfo=S.timezone(S.timedelta(hours=8))); usmkt.now_utc=lambda:dt.datetime(2030,1,1,tzinfo=dt.timezone.utc)
_w=S.weekly_cftc; S.weekly_cftc=lambda net,seen=None,n=None:_w(net,seen,n or S.now_tpe())
def w(f,h,rows):
    with open(os.path.join(W,f),'w',newline='') as fh: c=csv.writer(fh); c.writerow(h); c.writerows(rows)
def put(d,ph):
    cut=d+' 13:45' if ph=='eve' else (dt.date.fromisoformat(d)+dt.timedelta(1)).isoformat()+' 05:00'; e=bisect.bisect_right(T15,cut); s=bisect.bisect_left(T15,dates[max(0,bisect.bisect_left(dates,d)-55)]+' 08:00')
    w('tx_15m.csv',['time','open','high','low','close','volume','contract','session'],R15[s:e])
    w('tx_1d.csv',['time','open','high','low','close'],[[k]+TX[k] for k in sorted(TX) if k<=d][-400:])
    fr={k:v for k,v in FR.items() if k<=d}; json.dump(foreign.compute(fr),open(W+'/foreign.json','w')); foreign.save(dict(sorted(fr.items())[-320:]),W+'/foreign.csv')
    oo={k:v for k,v in OR.items() if k<=d}; json.dump(opt_foreign.compute(oo),open(W+'/opt_foreign.json','w')); opt_foreign.save(oo,W+'/opt_foreign.csv')
    for k,f in(('spx','spx_1d.csv'),('sox','sox_1d.csv'),('vix','vix_1d.csv')): w(f,['time','open','high','low','close'],[[q]+list(US[k][q]) for q in sorted(US[k]) if (q<d if ph=='eve' else q<=d)][-420:])
    w('etf_0050.csv',['date','close','adjclose'],[[k,*E50[k]] for k in sorted(E50) if k<=d][-400:])
    run=now[0].strftime('%Y-%m-%d'); w('cftc_nq.csv',['date','net','seen'],[[k,int(v),SEEN.get(k,'')] for k,v in sorted(CF.items()) if ((dt.date.fromisoformat(k)+dt.timedelta(4)).isoformat()<=run if k<S.SEMI else (SEEN.get(k) or '9')<=run)])
def go(d,ph):
    now[0]=dt.datetime.fromisoformat(d+'T17:00') if ph=='eve' else dt.datetime.fromisoformat(d)+dt.timedelta(days=1,hours=5,minutes=20)
    put(d,ph); o=S.build(W,offline=True); S.notify(o,W); json.dump(o,open(W+'/signals.json','w'),ensure_ascii=False); q=swing.run(W); return o,q
days=[d for d in dates if A0<=d<=END]; LOG=[]; bad=[]
for n,d in enumerate(days):
    for ph in('eve','morn'):
        o,q=go(d,ph); st=json.load(open(W+'/swing_state.json')); L=o['systems']['txLong']
        LOG.append(dict(d=d,ph=ph,on=o['lev8']['on'],spans=o['lev8']['spans'],pend=L['pending'],pos=L['pos'],small=(L['lev'] or {}).get('small'),block=night.blocked(o),busy10=gap10.busy_today(o),sl=o['sleeves']['tw'],ps=o['postShort'],short=o['systems']['txShort'],uf=o['usFilter'],night=o['night'],gap=o['gap10'],acct=o['ruleAccount'],log=o['log'],thirds=o['spread'],title=q['title']))
        # 兩支程式一致
        a,b=st['pos'],L['pos']
        if (a is None)!=(b is None): bad.append((d,ph,'有沒有部位不同',a,b))
        elif a:
            for k,t in(('entryDate',0),('entry',.01),('stop',1.01),('size',0),('lev',.002),('eq',.002)):
                if (a[k]!=b[k]) if t==0 else abs(a[k]-b[k])>t: bad.append((d,ph,k,a[k],b[k]))
            if bool(a.get('cut'))!=bool(b.get('cut')): bad.append((d,ph,'cut',a.get('cut'),b.get('cut')))
            if L['lev'].get('small') and abs(swing.eff_lev(st['small']['pos'])-L['lev']['small']['eff'])>.002: bad.append((d,ph,'小帳戶槓桿',swing.eff_lev(st['small']['pos']),L['lev']['small']['eff']))
        pa,pb=(st['pending'] or {}).get('action'),(L['pending'] or {}).get('action')
        if pa!=pb: bad.append((d,ph,'下一個開盤要做的事不同',pa,pb))
pickle.dump((LOG,sent,bad),open('/tmp/replay_%s_%s.pkl'%(A0,CAP),'wb'))
print(A0,END,CAP,len(days),'天；兩支程式不一致',len(bad),bad[:6]); print('log 錯誤',{str(x['log']) for x in LOG if any('ERR' in str(v) for v in x['log'].values())})
