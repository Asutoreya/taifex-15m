"""規格寫的夜盤『全部晚上 2017/5 起 +0.083 對 +0.046』：把週五、連假前也算進來對帳。"""
import sys,re; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/ver/s1')
import inspect,shorts as Q,numpy as np
src=inspect.getsource(Q.night).replace("if (dt.date.fromisoformat(d)-dt.date.fromisoformat(ev)).days!=1: continue","pass").replace('def night','def night_all'); exec(src,Q.__dict__)
T=Q.night_all(); r=np.array([t['r'] for t in T]); v=np.array([Q.atr[Q.dates.index(t['d'])]/Q.dc[Q.dates.index(t['d'])] for t in T]); wd=np.array([Q.dt.date.fromisoformat(t['d']).weekday()==4 for t in T]); h=v>=.015
f=lambda x:f'{len(x)} 筆 {x.mean():+.3f}'; print('含週五',f(r),'高',f(r[h]),'低',f(r[~h]),'｜只有週五晚上：高',f(r[h&wd]),'低',f(r[~h&wd]))
