import json,pandas as pd,numpy as np
P='/tmp/claude-0/s/639170154110/scratchpad/w/pack/'
s=pd.read_csv(P+'state.csv').set_index('date'); idx=list(s.index)
import bisect
for seg in('old','new'):
    T=json.load(open(P+f'trades_{seg}.json')); L=T['soxL']; print(seg,len(L), {k:v for k,v in L[0].items() if k not in('adds',)})
    for t in L:
        d=t['entryDate']; i=bisect.bisect_left(idx,d); st=s.state.iloc[i] if i<len(idx) else None
        j=bisect.bisect_left(idx,t['exitDate']); q=s.state.iloc[i:j+1]; fl=(q=='flat').mean()
        zf=s.z_fut.get(t.get('signalDate') or d); 
        print(d,t['exitDate'],'%6.2f%% R%5.2f'%(t['pct'],t['R']),str(t.get('why'))[:14].ljust(14),'進場時台灣帳戶',st,'期間空手比例%.0f%%'%(fl*100),t.get('src') or t.get('sig') or '')
