import json,urllib.request,urllib.parse,csv,time,datetime as D
S={'gc':'GC=F','gld':'GLD','dxy':'DX-Y.NYB','tnx':'^TNX','spx':'^GSPC','sox':'^SOX','vix':'^VIX','twii':'^TWII','e6':'6E=F','eurusd':'EURUSD=X','zn':'ZN=F','twd':'TWD=X','irx':'^IRX','ief':'IEF','uup':'UUP','m10y':'10Y=F','si':'SI=F','cl':'CL=F','jpy':'JPY=X','tlt':'TLT'}
for k,s in S.items():
    for a in range(4):
        try:
            u=f'https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(s)}?period1=0&period2=1798500000&interval=1d'
            j=json.load(urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0'}),timeout=40))['chart']['result'][0]; break
        except Exception as e: err=e; time.sleep(3*(a+1)); j=None
    if not j: print(k,'ERR',err); continue
    q=j['indicators']['quote'][0]; ad=(j['indicators'].get('adjclose') or [{}])[0].get('adjclose') or q['close']; off=j['meta'].get('gmtoffset',0); n=0
    rows={}
    for i,t in enumerate(j['timestamp']):
        if q['close'][i] is None or q['open'][i] is None: continue
        d=(D.datetime(1970,1,1)+D.timedelta(seconds=t+off)).strftime('%Y-%m-%d'); rows[d]=[q['open'][i],q['high'][i],q['low'][i],q['close'][i],ad[i]]
    w=csv.writer(open(f'/tmp/ext/y/{k}.csv','w',newline='')); w.writerow(['date','open','high','low','close','adj'])
    for d in sorted(rows): w.writerow([d]+rows[d])
    print(k,len(rows),min(rows),max(rows))
