import json,re
d=json.load(open('../page_data.json')); S=json.load(open('../../../data/signals.json'))
S.pop('log',None); S.pop('push',None)
for s in S['systems'].values(): s['trades']=s['trades'][-5:]
sh=[["2012-04-16","2012-06-18",5.19,1.64],["2013-06-24","2013-06-28",-2.68,-1.0],["2015-05-25","2015-06-25",2.73,1.27],["2016-12-26","2016-12-30",-1.58,-1.0],["2020-03-02","2020-03-03",-3.05,-1.0],["2021-09-27","2021-10-05",5.84,2.19],["2022-03-21","2022-04-06",0.02,0.0],["2022-04-18","2022-05-18",4.55,1.69],["2022-06-27","2022-07-08",5.36,1.5],["2024-07-29","2024-08-07",5.84,1.52],["2025-01-06","2025-01-07",-3.2,-1.37],["2025-03-10","2025-03-31",7.13,2.65]]
m=d['meta']
BT=dict(asof=d['asof'],s=d['s'],s50=d['s50'],sr=d['sr'],nb=d['nb'],yr={k:d['yr'][k] for k in('new','h50')},eq=d['eq'],h50=d['h50'],trades=d['trades'],posts=d['posts'],shorts=sh,us=d['us']['s'],n=m['n'],win=m['win'],avgR=m['avgR'],steps=d['steps'],top5=m['top5'],days=m['days'],held=m['held'],post=[m['postN'],m['postWin']],spans=m['spans'],cutN=m['cutN'])
z=m['zdays']; f=lambda x:('+' if x>0 else '−' if x<0 else '')+f'{abs(x):g}'
FILL={'N':m['n'],'TOP5':m['top5'],'Z4':z['4'],'Z5':z['5'],'Z6':z['6'],'Z7':z['7'],'PN':m['postN'],'PW':m['postWin'],'PA':f(m['postAvg']),'PWO':f(m['postWorst']),'BN':m['boostN'],'BW':m['boostWin'],'P1':m['post1N'],'NBW':f(round(d['nb']['dd'][0])),'C0':f"{d['steps'][-3][2]:.1f}",'C1':f"{d['steps'][-2][2]:.1f}",'B0':f"{d['steps'][-2][2]:.1f}",'B1':f"{d['steps'][-1][2]:.1f}",'BS0':f"{d['steps'][-2][4]:.2f}",'BS1':f"{d['steps'][-1][4]:.2f}",'BSN':m['bstN'],'CN':m['cutN'],'SPN':len(m['spans']),'SDD':round(abs(json.load(open('../flat_night/small.json'))['dd']))}
body=open('body.html',encoding='utf-8').read()
for k,v in FILL.items(): body=body.replace('{{'+k+'}}',str(v))
assert '{{' not in body, re.findall(r'{{\w+}}',body)
j=lambda x:json.dumps(x,ensure_ascii=False,separators=(',',':')).replace('<','\\u003c')
rd=lambda f:open(f,encoding='utf-8').read()
# 小季：骨架、圖、衣服、動作包成一塊（名字才不會和頁面其他地方撞到），台詞和互動接在後面
cat=rd('cat_rig.js')+'\nconst {CLO,WEAR,MOODS,ACT,PROPS,catMake}=(()=>{\n'+rd('cat_art.js')+rd('cat_cloth.js')+rd('cat_move.js')+'return{CLO,WEAR,MOODS,ACT,PROPS,catMake}})();\n'+rd('cat_talk.js')
js=rd('app.js').replace('/*__CAT__*/',cat).replace('/*__SKY__*/',rd('sky.js')).replace('__BT__',j(BT)).replace('__HC__',j(json.load(open('health_hist.json')))).replace('__SNAP__',j(S)).replace('__SYNC__',j(__import__('datetime').datetime.now(__import__('datetime').timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')))
open('index.html','w',encoding='utf-8').write(open('head.html',encoding='utf-8').read()+body+'<script>\n'+js+'</script></body></html>\n')
print(len(js), len(open('index.html').read()))
