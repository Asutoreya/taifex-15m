"""我自己重現：外資資料比 K 線晚到，swing.py 會不會漏訊號。只用複本，不推播、不連網。"""
import sys,os,json,copy,shutil
sys.dont_write_bytecode=True; B='/tmp/claude-0/s/639170154110/scratchpad/w/chk/'; sys.path[:0]=[B,B+'tools']
for k in list(os.environ):
    if k.startswith(('NTFY','SWING','NOTIFY')): os.environ.pop(k)
import swing,foreign
out=[]; swing.send=lambda t,m,p=3:(out.append(t) or True,'ok'); D=B+'tmpdata/'; shutil.rmtree(D,ignore_errors=True); shutil.copytree(B+'data',D)
fr=foreign.load(D+'foreign.csv'); days=sorted(fr); T='2026-12-24'; P=days[days.index(T)-1]
def write(z):
    f={k:dict(v) for k,v in fr.items()}
    if z is None: f={k:v for k,v in f.items() if k<T}
    else:
        nv=[f[d]['net'] for d in days]; i=days.index(T); ch=[nv[k]-nv[k-5] for k in range(max(5,i-60),i)]; m=sum(ch)/len(ch); sd=(sum((x-m)**2 for x in ch)/len(ch))**.5; f[T]['net']=nv[i-5]+z*sd
    j=foreign.compute(f); json.dump(j,open(D+'foreign.json','w')); return j['date'],j['z']
st=json.load(open(B+'data/swing_state.json')); st['lastBar']=P; st['sentKey']='x'; st['small']={'lastBar':P,'pos':None,'pending':None}; st.pop('base',None)
def go(seq,s0):
    json.dump(s0,open(D+'swing_state.json','w')); 
    for z in seq:
        dz=write(z); out.clear(); o=swing.run(D); s=json.load(open(D+'swing_state.json')); print('   外資資料日期 %s z %s → 狀態 %s、明天要做 %s、推播 %s'%(dz[0],dz[1],o['status'],(s['pending'] or {}).get('action'),out))
print('準時：K 線和外資一起到'); go([1.8],copy.deepcopy(st)); print('晚到：先有 K 線跑一次，外資後到再跑一次'); go([None,1.8],copy.deepcopy(st))
L=copy.deepcopy(st); pos={"entryDate":"2026-12-21","entry":37000.0,"atr0":1400.0,"stop":34200,"high":38500.0,"signalDate":"2026-12-18","z":1.6,"size":1.0}; swing.open_lev(pos,2.5,.15); L['pos']=pos; L['small']={'lastBar':P,'pos':copy.deepcopy(pos),'pending':None}
print('抱多單，外資轉空 準時'); go([-2.0],copy.deepcopy(L)); print('抱多單，外資轉空 晚到'); go([None,-2.0],copy.deepcopy(L))
