"""12/28 早上：跳空單在各種行情延遲／缺資料下，09:56 和 10:03 兩輪各推什麼。"""
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/ver/s1')
from simw import *
DAY='2026-12-28'; ss=lambda now:[(D('2026-12-25T15:00'),D('2026-12-26T05:00')),(D(DAY+'T08:45'),D(DAY+'T13:45'))]
ref=37988; atr=1416.2
def path(gap,hold):        # 開盤 ref+gap；10:00 在開盤價 +hold；之後慢慢走
    o=ref+gap; return linpath(D(DAY+'T08:45'),[(0,o),(30,o-hold*0.5),(75,o+hold),(300,o+hold*2)],300)
def one(truth,delay=0,head=0,fail=None,slow=.3,starts=('09:56:40','10:03:40'),cap='400000'):
    os.environ['SWING_CAPITAL']=cap; W=world('gap'); setfeed(Feed(truth,delay,head,ss,slow,fail)); sent.clear(); st=[]
    for s in starts:
        c=Clock(f'{DAY}T{s}'); CLK[0]=c; r,_=quiet(gap10.run_entry,W,now=c,sleep=c.sleep); st.append((r['status'],r['at'],r.get('why','')[:60]))
    return st,list(sent),W
print('== 方向、口數、停損（沒有延遲）==')
for nm,g,h in (('往上跳 +400、10 點 +60',400,60),('往下跳 −400、10 點 −60',-400,-60),('+400 但 10 點拉回',400,-60),('只跳 +250（門檻 283）',250,60)):
    st,x,_=one(path(g,h)); print('\n#',nm,st); [print('  ',a[0],a[1],'\n      '+a[2].replace('\n','\n      ')) for a in x]
print('\n== 延遲 ==')
for dl in (0,20,45,60,90,120,180,200,240,300,600,1200):
    st,x,_=one(path(400,60),delay=dl); print(f'延遲 {dl:4d} 秒：',st,'推播',[(a[0][6:],a[1]) for a in x])
print('\n== 開頭缺幾分鐘（鉅亨網少了前面幾根）==')
for hd in (0,1,2,5,15,30):
    st,x,W=one(path(400,60),head=hd); j=json.load(open(W+'gap10.json')); print(f'缺 {hd:2d} 分：',st[0],'開盤價當成',j.get('open'),'（真的 38388）',[a[1] for a in x])
