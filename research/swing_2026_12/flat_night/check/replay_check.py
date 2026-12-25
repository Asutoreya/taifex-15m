"""replay.py 的結果：每天『當時』的判斷，和最後一次跑完的歷史比。"""
import pickle,sys,re,collections,json
A0,CAP=sys.argv[1],sys.argv[2]; LOG,sent,bad=pickle.load(open('/tmp/replay_%s_%s.pkl'%(A0,CAP),'rb')); F=LOG[-1]; days=[x['d'] for x in LOG if x['ph']=='eve']; nx=dict(zip(days,days[1:])); E={x['d']:x for x in LOG if x['ph']=='eve'}; M={x['d']:x for x in LOG if x['ph']=='morn'}
err=[]
sys.path.insert(0,'/home/claude/taifex-15m/tools'); import signals as S
v8=F['spans']; cut=lambda d: S.cut_at({'spans':v8},d)
# 1 行情差：當時的狀態＝最後看回去的狀態
for d in days[:-1]:
    if E[d]['on']!=cut(nx[d]): err.append(('行情差',d,E[d]['on'],cut(nx[d])))
# 2 進出場：每次進場前一晚都有『明天進場』；每次『明天進場』都真的進場；倍數、停損一致
H=collections.OrderedDict()
for x in LOG:
    if x['pos']: H.setdefault(x['pos']['entryDate'],x['pos'])
for d in days[:-1]:
    p=(E[d]['pend'] or {}).get('action'); a=E[d]['pos']; b=E[nx[d]]['pos']; ent=b and b['entryDate']==nx[d] or any(t['entryDate']==nx[d] for t in F['night'] and [] )
    if p=='enter' and not (b and b['entryDate']==nx[d]): err.append(('說要進場卻沒進',d,b))
    if b and b['entryDate']==nx[d] and p!='enter': err.append(('進場前一晚沒說',d,p))
    if p=='enter' and b and b['entryDate']==nx[d]:
        if b['size']!=(E[d]['uf']['size'] or 1): err.append(('濾網倍數',d,b['size'],E[d]['uf']['size']))
        if bool(b.get('cut'))!=E[d]['on']: err.append(('進場時行情差',d,b.get('cut'),E[d]['on']))
    if p=='exit' and b and a and b['entryDate']==a['entryDate']: err.append(('說要出場卻還在',d))
# 3 0050：前一晚說的＝隔天手上的
for d in days[:-1]:
    s,t=E[d]['sl'],E[nx[d]]['sl']; w=s['weight'] if s['want'] else 0
    if abs(w-t['held'])>1e-9: err.append(('0050',d,s,t['held']))
# 4 夜盤單：當晚能不能做＝最後看回去能不能做；當晚的門檻＝歷史的門檻
NI={}; 
for x in LOG:
    l=x['night']['last']
    if l: NI[l['d']]=l
for d in days[:-1]:
    k=E[d]['block'][0]; l=NI.get(d); n=M[d]['night']['last']
    if k=='cal' and l and l['d']==d and l['dir']: err.append(('夜盤 日曆',d,l))
    if k=='busy' and l and l.get('dir'): err.append(('夜盤 規則有部位卻算了成績',d,E[d]['block'],l))
    if k=='' and (not l or l.get('busy') or l['why']=='規則有部位'): err.append(('夜盤 當晚說可以、後來說有部位',d,l))
    if k=='' and l and l['thr']!=E[d]['night']['next']['thr']: err.append(('夜盤門檻',d,l['thr'],E[d]['night']['next']))
# 5 早盤跳空單
G={}
for x in LOG:
    l=x['gap']['last']
    if l: G[l['d']]=l
for d in days[:-1]:
    b=E[d]['busy10']; l=G.get(nx[d])
    if l and bool(b)!=(l['why']=='規則有部位'): err.append(('跳空單',nx[d],b,l['why']))
# 6 外資轉空後放空：前一晚說的和隔天一致
for d in days[:-1]:
    a,b=E[d]['ps'],E[nx[d]]['ps']
    if a and a['status']=='pending' and not (b and b['entryDate']==nx[d]): err.append(('放空沒進',d,a,b))
    if b and b.get('entryDate')==nx[d] and not (a and a['status']=='pending'): err.append(('放空沒先說',d,a,b))
    m=M[d]['ps']
    if a and a['status']=='cover' and b and b['status'] in('hold','cover') and b['entryDate']==a['entryDate']: err.append(('說回補卻還抱',d,a,b))
    if a and a['status']=='hold' and b and b['status']=='done' and b['entryDate']==a['entryDate'] and m['status']!='cover': err.append(('回補沒先說',d,a,b))
print(A0,CAP,len(days),'天 | 兩程式不一致',len(bad),'| 當時和事後不同',len(err)); [print('  ',e) for e in err[:12]]
print('多單進場',len(H),'其中行情差',sum(bool(p.get('cut')) for p in H.values()),'半倉',sum(p['size']<1 for p in H.values()),'加大',sum(p['size']>1 for p in H.values()),'｜夜盤可做的晚上',sum(E[d]['block'][0]=='' for d in days),'有單',sum(bool(NI.get(d) and NI[d].get('dir')) for d in days),'｜跳空單日',sum(bool(G.get(d) and G[d]['dir']) for d in days),'｜行情差期間',v8)
c=collections.Counter(re.sub(r'[\d,\.]+','#',t[1])[:46] for t in sent); print('推播',len(sent),'則'); [print('   ',n,k) for k,n in c.most_common(40)]
