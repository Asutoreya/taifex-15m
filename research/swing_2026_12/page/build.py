import json,re
d=json.load(open('../page_data.json')); S=json.load(open('../../../data/signals.json'))
S.pop('log',None); S.pop('push',None)
for s in S['systems'].values(): s['trades']=s['trades'][-5:]
sh=[["2012-04-16","2012-06-18",5.19,1.64],["2013-06-24","2013-06-28",-2.68,-1.0],["2015-05-25","2015-06-25",2.73,1.27],["2016-12-26","2016-12-30",-1.58,-1.0],["2020-03-02","2020-03-03",-3.05,-1.0],["2021-09-27","2021-10-05",5.84,2.19],["2022-03-21","2022-04-06",0.02,0.0],["2022-04-18","2022-05-18",4.55,1.69],["2022-06-27","2022-07-08",5.36,1.5],["2024-07-29","2024-08-07",5.84,1.52],["2025-01-06","2025-01-07",-3.2,-1.37],["2025-03-10","2025-03-31",7.13,2.65]]
BT=dict(s=d['s'],s50=d['s50'],sr=d['sr'],nb=d['nb'],yr={k:d['yr'][k] for k in('new','h50')},eq=d['eq'],h50=d['h50'],trades=d['trades'],posts=d['posts'],shorts=sh,us=d['us']['s'],n=67,win=58,avgR='1.05',
 steps=[['舊規則（半倉補滿已含）',4313,78.6,-20.1,2.25],['＋零頭用正2 補滿',5496,84.0,-20.3,2.27],['＋0050 看波動買',5999,86.0,-17.9,2.39],['＋賺錢後補口數',6507,87.9,-17.9,2.40],['＋VIX 25 以上加大 1.5 倍（現在）',13980,106.6,-26.0,2.35]])
j=lambda x:json.dumps(x,ensure_ascii=False,separators=(',',':')).replace('<','\\u003c')
js=open('app.js',encoding='utf-8').read().replace('__BT__',j(BT)).replace('__SNAP__',j(S)).replace('__SYNC__',j(__import__('datetime').datetime.now(__import__('datetime').timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')))
open('index.html','w',encoding='utf-8').write(open('head.html',encoding='utf-8').read()+open('body.html',encoding='utf-8').read()+'<script>\n'+js+'</script></body></html>\n')
print(len(js), len(open('index.html').read()))
