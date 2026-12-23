"""規則健康檢查的起始檔：data/health.csv、health_parts.csv（2018/8/20～2026/12/23 回算）、health_base.json（基準、零件歷史、弱勢環境、誤報校準）。
2015/6～2018/8 用 GitHub Joshua6300018/Taifex_Crawler 的外資期貨淨部位（和 foreign.csv 重疊 85 天完全一致；沒有外資選擇權）。
用法：python health/seed.py <TXF_Foreign.csv 與 MXF_Foreign.csv 的資料夾> <輸出資料夾>"""
import sys, os, json, csv, math; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'))
OLDDIR,OUT=os.path.abspath(sys.argv[1]),os.path.abspath(sys.argv[2])
from live_backtest import *
import health as H
from concurrent.futures import ProcessPoolExecutor
P0,P1,P2,P3='2015-06-15','2018-08-08','2018-08-20','2026-12-23'
fnew,onew=foreign.load(R+'data/foreign.csv'),opt_foreign.load(R+'data/opt_foreign.csv')
def old_rows():
    def rdc(f):
        o={}
        for ln in open(os.path.join(OLDDIR,f)):
            a=ln.strip().split(',')
            if len(a)>=2 and a[0][:2]=='20': y,m,d=a[0].split('/'); o[f'{int(y):04d}-{int(m):02d}-{int(d):02d}']=float(a[1])
        return o
    t,m=rdc('TXF_Foreign.csv'),rdc('MXF_Foreign.csv'); out={d:{'net':v['net']} for d,v in fnew.items()}
    for d in set(t)&set(m):
        if d not in out: out[d]={'net':t[d]+m[d]/4}
    return out
FOLD=old_rows()
TX=S.add_ma([dict(b) for b in TX],200,'ma200')
FL=H.filters(TX,SPX,SOX,VIX)
def job(a):
    k,seg=a; w=(TX,ES,FL['all'],fnew,onew,P2,P3) if seg=='new' else (TX,ES,FL['all'],FOLD,{},P0,P1)
    if k=='d': return a,H.decompose(*w) if seg=='new' else H.decompose(*w,pool=('2015-05-20',P1))
    return a,H.parts(TX,ES,FL,*w[3:])
if __name__=='__main__':
    with ProcessPoolExecutor(2) as Q: r=dict(Q.map(job,[('d','new'),('d','old'),('p','new'),('p','old')]))
    x,o=r[('d','new')],r[('d','old')]; (b1,p1),(b0,p0)=r[('p','new')],r[('p','old')]
    sig=[a-b for a,b in zip(x['nb'],x['env'])]; so=[a-b for a,b in zip(o['nb'],o['env'])]
    c0=H.confidence(so); c1=H.confidence(sig,p0=c0[-1],prev=so[-H.VOL_N:])
    ztm={}
    if os.path.exists(R+'data/foreign_tmf.csv'):
        tmf={k:v[0] for k,v in H.load_kv(R+'data/foreign_tmf.csv',['net']).items()}; ztm=H.z_of({d:{'net':v['net']+tmf.get(d,0)/20} for d,v in fnew.items()}); ztm={d:z for d,z in ztm.items() if d in tmf}
    ut=H.usd_trend({k:(v[0]+v[1])/2 for k,v in H.load_kv(R+'data/usdtwd.csv',['buy','sell']).items()}) if os.path.exists(R+'data/usdtwd.csv') else {}
    T={b['d']:b for b in TX}; M2={b['d']:b['ma200'] for b in TX}; vd=sorted(VIX); D=x['dates']; rows=[]; pr=[]
    for i,d in enumerate(D):
        a=max(0,i-H.WIN+1); real=sum(x['nb'][a:i+1]); mine=sum(x['rule'][a:i+1]); b=T[d]; k=bisect.bisect_left(vd,d)-1; vx=VIX[vd[k]][3]; gap=b['c']/M2[d]-1; net=fnew[d]['net'] if d in fnew else None
        wk=H.weak_env(net,b['atr']/b['c'],vx,gap); u=ut.get(d)
        rows.append({'date':d,'back':1,'rule':round(x['rule'][i]*100,3),'env':round(x['env'][i]*100,3),'sig':round(sig[i]*100,3),'par':round((x['rule'][i]-x['nb'][i])*100,3),'conf':round(c1[i],4),'light':H.light_of(c1[i]),
            'beat':round(100*sum(sum(f[a:i+1])<real for f in x['fakes'])/len(x['fakes'])),'rank':1+sum(sum(v[a:i+1])>mine for q,v in x['nbs'].items() if q!=(5,1.5)),'z':ZT.get(d,''),'zTmf':ztm.get(d,''),'net':'' if net is None else round(net),
            'atrPct':round(b['atr']/b['c']*100,2),'vix':round(vx,2),'gap200':round(gap*100,1),'weak':sum(w['on'] for w in wk),'ok':'','usd':round(u[0],4) if u else '','usdTrend':u[1] if u else '','at':'2026-12-23 回算'})
        pr.append({'date':d,**{k:round(p1[k][d]*100,3) for k,_ in H.PARTS}})
    H.save_log(os.path.join(OUT,'health.csv'),H.COLS,rows); H.save_log(os.path.join(OUT,'health_parts.csv'),['date']+[k for k,_ in H.PARTS],pr)
    yr=lambda v:round(float(np.mean(v))*25200,1); shp=lambda v:round(float(np.mean(v)/np.std(v,ddof=1)*252**.5),2)
    def summ(z,a,b):
        j=[i for i,d in enumerate(z['dates']) if a<=d<=b]; g=lambda f:np.array([f(i) for i in j]); q={'rule':g(lambda i:z['rule'][i]),'env':g(lambda i:z['env'][i]),'sig':g(lambda i:z['nb'][i]-z['env'][i]),'par':g(lambda i:z['rule'][i]-z['nb'][i])}
        return {**{k:yr(v) for k,v in q.items()},'sharpe':{k:shp(v) for k,v in q.items()},'days':len(j)}
    PER=[('2015/6～2018/8',o,P0,P1),('2018/8～2021',x,P2,'2021-12-31'),('2022～2024',x,'2022-01-01','2024-12-31'),('2025～2026',x,'2025-01-01',P3),('2018/8～2026/12',x,P2,P3)]
    base={'made':'2026-12-23','sum':{n:summ(z,a,b) for n,z,a,b in PER},'parts':{},'periods':[p[0] for p in PER[:4]]}
    for k,_ in H.PARTS: base['parts'][k]=[yr([v for d,v in (p0 if z is o else p1)[k].items() if a<=d<=b]) for n,z,a,b in PER[:4]]
    # 弱勢環境：2015～2026 每天（前一天就知道的狀態）
    al=[(d,so[i],o['rule'][i]) for i,d in enumerate(o['dates'])]+[(d,sig[i],x['rule'][i]) for i,d in enumerate(D)]; idx=[b['d'] for b in TX]; pv={idx[i]:idx[i-1] for i in range(1,len(idx))}; W={}
    def wk(d):
        q=pv[d]; b=T[q]; k=bisect.bisect_left(vd,q)-1; return {w['key']:w['on'] for w in H.weak_env(FOLD[q]['net'] if q in FOLD else None,b['atr']/b['c'],VIX[vd[k]][3],b['c']/M2[q]-1)}
    st_=[(d,s,r_,wk(d)) for d,s,r_ in al]
    for k,n in (('net','外資期貨淨多單超過 2 萬口'),('calm','低波動（ATR 不到 1.1% 而且 VIX 不到 16）'),('ma200','台指離 200 日線 3% 以內')):
        a=[s for d,s,r_,w in st_ if w[k]]; b=[s for d,s,r_,w in st_ if not w[k]]; W[k]={'name':n,'days':len(a),'sigOn':yr(a),'sigOff':yr(b),'shOn':shp(a),'shOff':shp(b)}
    n3=[(sum(w.values()),s) for d,s,r_,w in st_]; W['count']={str(c):{'days':sum(1 for a,_ in n3 if a==c),'sig':yr([s for a,s in n3 if a==c]) if any(a==c for a,_ in n3) else None} for c in range(4)}
    base['weak']=W
    # calib.py 跑出來的數字
    base['calib']={'note':'模擬：訊號有效＝年化夏普 1.1（回測的六成、2015～2018 的水準多一點），失效＝換成假訊號；每年 10% 機率失效','yellow':{'line':.6,'false1y':13,'false2y':28,'hit1y':43,'hit2y':78,'months':14},'red':{'line':.4,'false1y':2,'false2y':8,'hit1y':15,'hit2y':48,'months':25}}
    json.dump(base,open(os.path.join(OUT,'health_base.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=1); print(json.dumps(base,ensure_ascii=False,indent=1))
    print('把握度 舊段 最低',round(min(c0),2),o['dates'][c0.index(min(c0))],'末',round(c0[-1],2),'新段 最低',round(min(c1),2),D[c1.index(min(c1))],'末',round(c1[-1],3))
    json.dump({'od':o['dates'],'oc':c0,'os':so,'oe':o['env'],'or':o['rule'],'nd':D,'nc':c1,'ns':sig,'ne':x['env'],'nr':x['rule'],'fk':x['fakes'],'fo':o['fakes']},open(os.path.join(OUT,'_seed_full.json'),'w'))
