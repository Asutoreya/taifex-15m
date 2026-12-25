"""假設 A：外資資料比 K 線晚到時，swing.py 會不會漏掉進場／出場訊號（線上程式的私人副本，不推播、不連網）。"""
import sys,os,json,shutil,csv,copy
sys.dont_write_bytecode=True
S='/tmp/claude-0/s/639170154110/scratchpad/'; R=S+'ver/repo/'
sys.path[:0]=[R,R+'tools']
for k in ('NTFY_TOPIC','SWING_LIVE','SWING_CAPITAL','SWING_SMALL'): os.environ.pop(k,None)
import swing,signals,foreign,opt_foreign
W=S+'ver/tmp/latez/'; shutil.rmtree(W,ignore_errors=True); shutil.copytree(R+'data',W)
sent=[]; swing.send=lambda t,m,p=3:(sent.append((t,m)) or True,'ok')
DAY='2026-12-24'; PREV='2026-12-23'
fr=foreign.load(W+'foreign.csv'); print('外資最後幾天',list(fr)[-3:],fr[DAY])
def putz(day_z,label):
    """day_z=None：還沒到（最新只有前一天）；數字：當天淨部位改成讓 z＝這個值。"""
    f=dict(fr)
    if day_z is None: f.pop(DAY)
    else:
        ds=sorted(f); i=ds.index(DAY); nv=[f[d]['net'] for d in ds]
        ch=[nv[k]-nv[k-5] for k in range(max(5,i-60),i)]; m=sum(ch)/len(ch); sd=(sum((x-m)**2 for x in ch)/len(ch))**.5
        n=nv[i-5]+day_z*sd; f[DAY]=dict(f[DAY],net=n)
    j=foreign.compute(f); json.dump(j,open(W+'foreign.json','w')); foreign.save(f,W+'foreign.csv'); print(label,'| 外資日期',j['date'],'z',j['z'])
def reset(st):
    json.dump(st,open(W+'swing_state.json','w')); sent.clear()
def show(o):
    print('   swing 標題：',o['title'],'| stale',o['stale'],'| pending',o['pending'] and o['pending']['action'],'| 推了',[t for t,_ in sent]); sent.clear()
st0=json.load(open(R+'data/swing_state.json')); st0['lastBar']=PREV; st0['sentKey']='2026-12-23|2026-12-23|flat'; st0['small']={'lastBar':PREV,'pos':None,'pending':None}
print('\n=== 對照組：外資準時到（z=+1.8）===')
reset(copy.deepcopy(st0)); putz(1.8,'17:00'); show(swing.run(W))
print('\n=== 晚到：先跑一次（外資還是前一天），之後資料到了再跑（z=+1.8）===')
reset(copy.deepcopy(st0)); putz(None,'第一次'); show(swing.run(W)); putz(1.8,'第二次'); o=swing.run(W); show(o); print(o['message'])
o2=signals.build(W,offline=True); L=o2['systems']['txLong']; print('   signals.py 同一份資料：pending',L['pending'])
