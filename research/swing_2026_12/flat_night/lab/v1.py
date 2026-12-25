"""獨立重算（不用 lab 裡任何程式）：夜盤「美股開盤 30 分順勢單」。原始 1 分K＋美東時區換算；日K自己合成、ATR 自己算。"""
import numpy as np, pandas as pd, json
from zoneinfo import ZoneInfo
z=np.load('/home/claude/work/tech/tx1m.npz',allow_pickle=True); dates=list(z['dates']); ses=z['ses']; day=z['day']; key=z['key']
df=pd.DataFrame({'day':day,'ses':ses,'key':key,'o':z['o'],'h':z['h'],'l':z['l'],'c':z['c']})
d1=df[df.ses==1].groupby('day').agg(o=('o','first'),h=('h','max'),l=('l','min'),c=('c','last')).reindex(range(len(dates)))
pc=d1.c.ffill().shift(1); tr=pd.concat([d1.h,pc],axis=1).max(axis=1)-pd.concat([d1.l,pc],axis=1).min(axis=1); atr=tr.rolling(20).mean().shift(1); prevc=d1.c.shift(1)
st=json.load(open('/home/claude/work/state_new.json')); so=json.load(open('/home/claude/work/state_old.json')); 
print('狀態檔格式',type(st),list(st.items())[:2] if isinstance(st,dict) else st[:2])
nig={k:g for k,g in df[df.ses==0].groupby('day')}; dayo=df[df.ses==1].groupby('day').first()
print('夜盤 key 範圍',df[df.ses==0].key.min(),df[df.ses==0].key.max(),'日盤',df[df.ses==1].key.min(),df[df.ses==1].key.max())
