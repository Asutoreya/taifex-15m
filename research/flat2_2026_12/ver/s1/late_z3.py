"""假設 A 再續（整支 swing.run）：手上有多單、當天碰停損或外資轉空，外資資料晚到時的推播。"""
import sys,os,json,shutil,copy
sys.dont_write_bytecode=True
S='/tmp/claude-0/s/639170154110/scratchpad/'; R=S+'ver/repo/'
sys.path[:0]=[R,R+'tools']
for k in ('NTFY_TOPIC','SWING_LIVE','SWING_CAPITAL','SWING_SMALL'): os.environ.pop(k,None)
import swing,signals,foreign
W=S+'ver/tmp/latez3/'; shutil.rmtree(W,ignore_errors=True); shutil.copytree(R+'data',W)
sent=[]; swing.send=lambda t,m,p=3:(sent.append((t,m)) or True,'ok')
DAY,PREV='2026-12-24','2026-12-23'; fr=foreign.load(W+'foreign.csv')
def putz(z):
    f=dict(fr)
    if z is None: f.pop(DAY)
    else:
        ds=sorted(f); i=ds.index(DAY); nv=[f[d]['net'] for d in ds]; ch=[nv[k]-nv[k-5] for k in range(max(5,i-60),i)]; m=sum(ch)/len(ch); sd=(sum((x-m)**2 for x in ch)/len(ch))**.5
        f[DAY]=dict(f[DAY],net=nv[i-5]+z*sd)
    json.dump(foreign.compute(f),open(W+'foreign.json','w'))
bars=swing.add_atr(swing.daily_bars(W+'tx_15m.csv')); b=[x for x in bars if x['d']==DAY][0]; print('12/24 日盤',b['o'],b['h'],b['l'],b['c'],'ATR',round(b['atr']))
def pos(stop):
    p={'entryDate':PREV,'entry':38800.0,'atr0':1400.0,'stop':stop,'high':39000.0,'size':1.0,'lev':1.9,'n':1.9*1e0,'eq':1.0,'mk':38700.0,'z':1.7,'why':'x'}
    return p
import inspect; src=inspect.getsource(swing.step); 
def mk(stop):
    # 讓線上程式自己開一筆：pending enter 在 12/22 收盤、12/23 進場
    st={'lastBar':'2026-12-22','pos':None,'pending':{'action':'enter','signalDate':'2026-12-22','z':1.7,'oz':None,'why':'外資期貨 z +1.70 ≥ +1.5','atr':1400.0,'close':38800.0,'size':1.0,'filter':None},'trades':[]}
    st['small']=copy.deepcopy({k:st[k] for k in('lastBar','pos','pending')}); bb=swing.add_ma60(swing.add_atr(swing.daily_bars(W+'tx_15m.csv')),W); cutb=[x for x in bb if x['d']<=PREV]
    swing.step(st,cutb,{PREV:.2},{},None,2.5,.15); swing.step(st['small'],cutb,{PREV:.2},{},None,2.5,.15)
    for s in (st,st['small']): s['pos']['stop']=stop
    st['sentKey']='x'; return st
def go(nm,stop,seq):
    json.dump(mk(stop),open(W+'swing_state.json','w')); print('\n#',nm)
    for z in seq:
        sent.clear(); putz(z); o=swing.run(W); print('  外資','還沒到' if z is None else f'z {z:+.1f}','→',o['title'],'| 推播：',[(t,m.split(chr(10))[0]) for t,m in sent])
go('碰停損，外資準時',b['l']+50,[.2]); go('碰停損，外資晚到',b['l']+50,[None,.2])
go('外資轉空 z=−2，準時',30000,[-2.]); go('外資轉空 z=−2，晚到',30000,[None,-2.])
