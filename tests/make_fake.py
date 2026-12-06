import io, zipfile, random, sys
from datetime import date, timedelta, datetime
sys.path.insert(0,'.')
random.seed(1)
tds=[]; d=date(2026,11,2)
while len(tds)<12:
    if d.weekday()<5: tds.append(d)
    d+=timedelta(days=1)
price=20000.0
files={}
for i,td in enumerate(tds):
    prev = tds[i-1] if i else td-timedelta(days=3)
    rows=["成交日期,商品代號,到期月份(週別),成交時間,成交價格,成交數量(B+S),近月價格,遠月價格,開盤集合競價 "]
    def emit(cal, t0, t1):
        global price
        t=t0
        while t<t1:
            price+=random.gauss(0,3)
            for m,q in (("202612",random.randint(1,8)*2),("202701",2)):
                rows.append(f"{cal:%Y%m%d},TX     ,{m}     ,{t//3600:02d}{t%3600//60:02d}{t%60:02d},{price+(0 if m=='202612' else 40):.0f},{q},-,-,")
            rows.append(f"{cal:%Y%m%d},MTX    ,202612     ,{t//3600:02d}{t%3600//60:02d}{t%60:02d},{price:.0f},4,-,-,")
            rows.append(f"{cal:%Y%m%d},TX     ,202612/202701,{t//3600:02d}{t%3600//60:02d}{t%60:02d},40,2,{price:.0f},{price+40:.0f},")
            t+=random.randint(5,40)
    # night: calendar labeling
    emit(prev,15*3600,24*3600); emit(prev+timedelta(days=1),0,5*3600+1)
    emit(td,8*3600+45*60,13*3600+45*60+1)
    b=io.BytesIO(); z=zipfile.ZipFile(b,'w'); z.writestr(f"Daily_{td:%Y_%m_%d}.csv","\n".join(rows).encode('big5')); z.close()
    files[f"Daily_{td:%Y_%m_%d}.zip"]=b.getvalue()
import pickle; pickle.dump((tds,files),open('tests/fx.pkl','wb'))
print(len(files))
