"""FinMind TaiwanFuturesDaily 的夜盤日期：是交易日還是夜盤開始那天？拿 data/bars（期交所逐筆合成）比。"""
import pandas as pd, csv, glob, os, sys
sys.dont_write_bytecode=True
S='/tmp/claude-0/s/639170154110/scratchpad/'; R=S+'ver/repo/'
fd=pd.read_csv(S+'w/tech/txd/fm_tx_daily.csv',dtype={'contract_date':str}); fd=fd[fd.contract_date.str.len()==6]
bars={}
for f in sorted(glob.glob(R+'data/bars/*.csv')):
    td=os.path.basename(f)[:10]
    for r in csv.DictReader(open(f)):
        bars.setdefault((td,r['session']),[]).append((r['time'],float(r['open']),float(r['high']),float(r['low']),float(r['close']),r['contract'],float(r['volume'])))
n=0; bad=0; rows=[]
for (td,ses),b in sorted(bars.items()):
    q=fd[(fd.date==td)&(fd.trading_session==('after_market' if ses=='night' else 'position'))]
    if len(q)==0: continue
    q=q.sort_values('volume').iloc[-1]
    o=(b[0][1],max(x[2] for x in b),min(x[3] for x in b),b[-1][4]); f=(q.open,q['max'],q['min'],q.close)
    n+=1; ok=o==f; bad+=not ok
    rows.append((td,ses,b[0][5],q.contract_date,ok,o,f))
print('比對',n,'不同',bad)
for r in rows:
    if not r[4]: print(r)
print(rows[-3:])
