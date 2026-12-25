"""用 git 歷史（只讀）看每個交易日：K線、外資期貨、外資選擇權、swing_state.lastBar 各自第一次出現在 main 的時間。"""
import subprocess,json,collections,sys
G=['git','-C','/tmp/claude-0/s/639170154110/scratchpad/rb']
def sh(*a): return subprocess.run(G+list(a),capture_output=True,text=True).stdout
log=sh('log','--reverse','--format=%h %ad','--date=format-local:%Y-%m-%d %H:%M',sys.argv[1]).strip().split('\n')
import os
first=collections.defaultdict(dict); prevkey=None
def tail(h,p):
    t=sh('show',f'{h}:{p}').strip().split('\n'); return t[-1].split(',')[0][:16] if t and t[0] else ''
rows=[]
last=None
for l in log:
    h,d,t=l.split(' ')[:3]
    if d<'2026-12-07': continue
    tree=sh('ls-tree',h,'data/foreign.csv','data/opt_foreign.csv','data/tx_15m.csv','data/swing_state.json')
    if tree==last: continue
    last=tree
    f,o,k=tail(h,'data/foreign.csv'),tail(h,'data/opt_foreign.csv'),tail(h,'data/tx_15m.csv')
    try: s=json.loads(sh('show',f'{h}:data/swing_state.json')); lb=s.get('lastBar'); sk=s.get('sentKey')
    except Exception: lb=sk=None
    rows.append((d+' '+t,h,k,f,o,lb,sk))
p=None
for r in rows:
    if r[2:]!=p: print(*r,sep=' | ')
    p=r[2:]
json.dump(rows,open('/tmp/claude-0/s/639170154110/scratchpad/ver/tmp/arrive.json','w'))
