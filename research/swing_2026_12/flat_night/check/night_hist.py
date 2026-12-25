"""線上程式 tools/night.py 的 history() 跑全部歷史 1 分K（合成 15 分K），和研究的 101 筆比對。"""
import sys,json,csv,numpy as np,pandas as pd,datetime as dt,bisect
sys.path.insert(0,'/home/claude/taifex-15m/tools')
import night,mktdays,gap10,swing
z=np.load('/home/claude/work/tech/tx1m.npz',allow_pickle=True); dates=[str(x) for x in z['dates']]
D=pd.DataFrame({k:z[k] for k in('day','ses','key','o','h','l','c')})
D['b']=((D.key-1)//15)*15
G=D.groupby(['day','ses','b'],sort=True).agg(o=('o','first'),h=('h','max'),l=('l','min'),c=('c','last')).reset_index()
rows=[]
for r in G.itertuples():
    d=dates[r.day]; pv=dates[r.day-1] if r.day else None
    if r.ses==0:
        if pv is None: continue
        t=dt.datetime.fromisoformat(pv)+dt.timedelta(minutes=int(r.b)+1440) if r.b<0 else dt.datetime.fromisoformat(pv)+dt.timedelta(days=1,minutes=int(r.b))
        ses='night'
    else: t=dt.datetime.fromisoformat(d)+dt.timedelta(minutes=int(r.b)); ses='day'
    rows.append(dict(time=t.strftime('%Y-%m-%d %H:%M'),open=r.o,high=r.h,low=r.l,close=r.c,contract='x',session=ses))
print(len(rows),rows[-1])
# 日K與 ATR：研究用的（day session，1 分K 日盤）
dd=D[D.ses==1].groupby('day').agg(o=('o','first'),h=('h','max'),l=('l','min'),c=('c','last')); tx=swing.add_atr([{'d':dates[i],'o':a.o,'h':a.h,'l':a.l,'c':a.c} for i,a in dd.iterrows()])
S={}
for g in('old','new'): S.update(json.load(open(f'/home/claude/work/state_{g}.json')))
H=set(json.load(open('/home/claude/work/lab/held_night.json')))
TW=set(dates); spx=[r['date'] if 'date' in r else r['time'] for r in csv.DictReader(open('/home/claude/work/world/us_spx.csv'))] if __import__('os').path.exists('/home/claude/work/world/us_spx.csv') else None
import glob; print(glob.glob('/home/claude/work/world/*spx*')[:5], glob.glob('/home/claude/work/world/*gspc*')[:5])
US=set(spx) if spx else None
mktdays.is_open=lambda d,mk='TW': d in TW if mk=='TW' else (d in US if US else dt.date.fromisoformat(d).weekday()<5)
def nx(d,mk='TW'):
    x=dt.date.fromisoformat(d)+dt.timedelta(1)
    for _ in range(30):
        if mktdays.is_open(x.isoformat(),mk): return x.isoformat()
        x+=dt.timedelta(1)
    return '9999-12-31'
mktdays.next_day=nx
free=lambda e,d: d in S and S[d][0]=='flat' and d not in H
h=night.history(rows,tx,free); T=[x for x in h if x['dir'] and x.get('exit') is not None]
x=np.array([t['r'] for t in T]); xs=np.array([t['rS'] for t in T])
def st(x): c=np.cumsum(x); k=m=0
def show(x):
    c=np.cumsum(x); m=k=0
    for v in x: k=k+1 if v<=0 else 0; m=max(m,k)
    return '%d 筆 勝率%.1f%% 每筆%+.3f t%.2f 最大回落%.1f 連虧%d'%(len(x),(x>0).mean()*100,x.mean(),x.mean()/x.std()*len(x)**.5,(c-np.maximum.accumulate(np.r_[0,c])[1:]).min(),m)
print('停損0.75',show(x)); print('停損0.5 ',show(xs))
R=list(csv.DictReader(open('/home/claude/work/verify/night_trades.csv'))); rd={r['日']:r for r in R}
md={nx(t['d']):t for t in T}; print('研究',len(rd),'線上',len(md),'只有研究',sorted(set(rd)-set(md)),'只有線上',sorted(set(md)-set(rd)))
bad=[(d,rd[d]['向'],md[d]['dir'],round(float(rd[d]['ATR開']),3),md[d]['r'],md[d]['how'],rd[d]['因']) for d in sorted(set(rd)&set(md)) if int(rd[d]['向'])!=md[d]['dir'] or abs(float(rd[d]['ATR開'])-md[d]['r'])>.02]; print('不同',len(bad),bad[:12])
json.dump([{k:v for k,v in t.items()} for t in h],open('night_prod.json','w'))
