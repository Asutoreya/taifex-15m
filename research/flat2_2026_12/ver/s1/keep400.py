"""KEEP＝400 根日K：以後視窗往後滑 k 根，signals.py 重算 2026/6 起的歷史會不會跟著變（行情差狀態、規則帳戶、過去的單）。"""
import sys,os,json,shutil,csv
sys.dont_write_bytecode=True
S_='/tmp/claude-0/s/639170154110/scratchpad/'; R=S_+'ver/repo/'; sys.path[:0]=[R,R+'tools']
for k in ('NTFY_TOPIC','SWING_LIVE','SWING_CAPITAL','SWING_SMALL'): os.environ.pop(k,None)
import signals,swing,io,contextlib
rows=open(R+'data/tx_1d.csv').read().strip().split('\n'); print('日K',len(rows)-1,rows[1][:10],rows[-1][:10])
base=None
for k in (0,40,80,120,160,200,240,270):
    W=S_+'ver/tmp/keep/'; shutil.rmtree(W,ignore_errors=True); shutil.copytree(R+'data',W); open(W+'tx_1d.csv','w').write('\n'.join([rows[0]]+rows[1+k:])+'\n')
    h=W+'hist/tx_1d.csv'
    if os.path.exists(h): os.remove(h)      # 線上把 hist 也讀進來，但 KEEP 會切掉舊的
    b=io.StringIO()
    with contextlib.redirect_stdout(b): o=signals.build(W,offline=True)
    L=o['systems']['txLong']; T=[(t['entryDate'],t['exitDate'],t['size'],t.get('wR')) for t in (L.get('trades') or L.get('recent') or [])]
    v=(o['lev8']['on'],o['lev8'].get('dd'),(o['ruleAccount'] or {}).get('dd'),(o['ruleAccount'] or {}).get('eq'))
    print(f'視窗往後滑 {k:3d} 根（從 {rows[1+k][:10]} 起；約 {k/20.5:.0f} 個月後）','行情差/回檔/規則帳戶',v,'過去的單',T[-4:])
