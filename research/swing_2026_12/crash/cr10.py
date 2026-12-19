"""VIX 加大的單用比較緊的停損：初始 k0（ATR 倍數）、移動停損 trail，只改加大的單。"""
import sys, inspect, itertools; sys.path.insert(0,'/home/claude/work/st')
from live_backtest import *
import signals as SG
import os; _c=os.getcwd(); os.chdir('/home/claude/work/st'); from zvar import zc; os.chdir(_c)
import foreign, opt_foreign
print('=====')
src=inspect.getsource(SG.simulate)
src=src.replace('"stop": round(e - side * k0 * a, 2)','"stop": round(e - side * (KB if (sizes or {}).get(sd, 1.0) > 1 else k0) * a, 2)')
src=src.replace('round(pos["ext"] - trail * b["atr"], 2)','round(pos["ext"] - (TB if pos.get("size", 1.0) > 1 else trail) * b["atr"], 2)')
assert src.count('KB')==1 and src.count('TB')==1
exec(src,SG.__dict__)
M=10*36915/10700
def run(kb,tb,**kw):
    SG.KB,SG.TB=kb,tb; R_,tx,sx=rules(end='2026-12-17',**kw); return R_,tx
def per(v,a,b):
    w=[x for x in v if a<=x[0]<=b]; b0=[x for x in v if x[0]<a]; b0=b0[-1][1] if b0 else 1.
    return st([(x[0],x[1]/b0) for x in w])
res={}
for kb,tb in [(2,3),(1.5,3),(1,3),(2,2.5),(2,2),(1.5,2.5),(1.5,2),(1,2)]:
    R_,tx=run(kb,tb); v=account(R_,tx,mult=M); s=st(v); a=per(v,'2018-01-01','2021-12-31'); b=per(v,'2022-01-01','2026-12-31'); s8=st(account(R_,tx,mult=M,cap=8e4))
    bt=[t for t in R_['txL'][1] if t['size']>1]
    res[(kb,tb)]=s
    print(f"初始 {kb}ATR 移動 {tb}ATR｜40萬 {s['fin']:6.0f}萬 年化 {s['cagr']:5.1f}% Sh {s['sh']:.2f} 回檔 {s['dd']:5.1f}%｜8萬 {s8['fin']/5:5.0f}萬 {s8['dd']:5.1f}%｜前段 {a['cagr']:5.1f}%/{a['dd']:5.1f}% 後段 {b['cagr']:5.1f}%/{b['dd']:5.1f}%｜加大單 {len(bt)} 筆 賺 {sum(t['pct']>0 for t in bt)} 筆 合計 {sum(t['wR'] for t in bt):+.1f}R")
    if (kb,tb) in [(2,3),(1.5,3),(1,3),(2,2)]:
        print('    ',' '.join(f"{t['entryDate'][2:]} {t['pct']:+.1f}%{'停' if '停損' in t['why'] else ''}" for t in bt))
