# 突發消息檢查用的倍數算法和 swing.py 對照（隨機狀態）
import sys,json,random,re,io,contextlib
sys.path.insert(0,'/home/claude/taifex-15m/tools'); sys.path.insert(0,'/home/claude/taifex-15m')
import swing,signals as S
src=open(''+__import__('os').path.dirname(__import__('os').path.abspath(__file__))+'/news_pos.py').read(); base=json.load(open('/home/claude/taifex-15m/data/signals.json')); R=random.Random(3); bad=0; n=0
for i in range(6000):
    s=json.loads(json.dumps(base)); c=round(R.uniform(20000,60000)); a=round(c*R.uniform(.012,.07),1); s['tx'].update(close=c,atr=a)
    on=R.random()<.5; s['lev8'].update(on=on,spans=R.choice([[],[['2026-12-01','2026-12-10']],[['2026-12-15',None]]] if not on else [[['2026-12-15',None]]]))
    if not on and s['lev8']['spans'] and s['lev8']['spans'][-1][1] is None: s['lev8']['spans']=[]
    st=R.choice(['enter','pend','hold','rpend','rpos','flat']); k=R.choice([.5,1,1.5]); s['usFilter']['size']=k; ent=R.choice(['2026-12-05','2026-12-12','2026-12-18']); s['postShort']=None
    if st=='enter': s['systems']['txLong']['pending']={'action':'enter'}
    if st=='pend': s['postShort']={'status':'pending','entryDate':None}
    if st=='hold': s['postShort']={'status':'hold','entryDate':ent}
    if st=='rpend': s['systems']['txShort']['pending']={'action':'enter'}
    if st=='rpos': s['systems']['txShort']['pos']={'entryDate':ent}
    json.dump(s,open('/tmp/s.json','w')); b=io.StringIO()
    with contextlib.redirect_stdout(b): exec(compile(src,'pos','exec'),{})
    L=b.getvalue().strip().split('\n'); got=[float(re.search(r'規則部位 \S+ ([\d.]+) 倍',x)[1]) for x in L]
    cut=S.cut_at(s['lev8'],ent) if st in('hold','rpos') else on
    want=[]
    for cap in (3e6,4e5):
        w={'enter':lambda:swing.long_lev(c,a,cap,k,cut=cut),'pend':lambda:swing.post_lev(c,a,cap,s['postK'],cut),'hold':lambda:swing.post_lev(c,a,cap,s['postK'],cut),'flat':lambda:0}.get(st,lambda:swing.lev_cap(c,a,*S.RETAIL_LEV)*(.8 if cut else 1))(); want.append(round(w,2))
    n+=1
    if any(abs(x-y)>.011 for x,y in zip(got,want)): bad+=1; print(st,on,cut,k,got,want) if bad<6 else 0
print('比對',n,'不同',bad)
