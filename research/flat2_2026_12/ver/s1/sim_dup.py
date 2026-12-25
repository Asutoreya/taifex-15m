"""重複推播檢查：鉅亨網很慢（每次 30 秒逾時）時，第一輪就拖過 10:02 → 『自己看』會不會推兩次；以及第一輪推『自己看』、第二輪又推訊號。夜盤單同樣檢查。"""
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/ver/s1')
from simw import *
DAY='2026-12-28'; ss=lambda now:[(D('2026-12-25T15:00'),D('2026-12-26T05:00')),(D(DAY+'T08:45'),D(DAY+'T13:45'))]
def path(gap,hold): o=37988+gap; return linpath(D(DAY+'T08:45'),[(0,o),(30,o-hold*0.5),(75,o+hold),(300,o+hold*2)],300)
def run(feed):
    os.environ['SWING_CAPITAL']='400000'; W=world('dup'); setfeed(feed); sent.clear(); end=None
    for s in ('09:56:40','10:03:40'):
        c=Clock(f'{DAY}T{s}'); 
        if end and end>c.t: c.t=end+timedelta(seconds=40)       # concurrency：排隊等前一輪結束
        CLK[0]=c; r,_=quiet(gap10.run_entry,W,now=c,sleep=c.sleep); end=c.t
    return [(a[0][6:],a[1]) for a in sent]
print('每次抓都 30 秒逾時、一直失敗：',run(Feed(path(400,60),0,0,ss,30,lambda n:True)))
print('每次 30 秒逾時、10:05 恢復：',run(Feed(path(400,60),0,0,ss,30,lambda n:n<D(DAY+'T10:05:00'))))
