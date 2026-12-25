"""規格 1 的 b（台指部分）：同向 − 反向 的差距，分晚上種類、隔天有沒有開、前後段；t 用兩組平均差。
p1＝22:00/23:00 開盤價、結算日用次月收盤（照規格文字）。"""
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/ver/s3')
from q1a import *
for t in T: t['qo']=[(t['E'][EM.index(m)]-t['p0'])/t['A'] for m in QM]
def two(f,qm=30,qt=.15,gt=0.,sl=.75,Tq=T):
    k=QM.index(qm); j=EM.index(qm); l=SL.index(sl); s,o=[],[]
    for t in Tq:
        if not t['us'] or not f(t): continue
        q=t['qo'][k]; g=t['G']
        if not abs(q)>qt or not np.isfinite(g) or not abs(g)>gt: continue
        (s if g*q>0 else o).append(t['R'][j,0 if q>0 else 1,l])
    return np.array(s),np.array(o)
def line(nm,f,**k):
    s,o=two(f,**k)
    if min(len(s),len(o))<4: print(f'{nm:30s} 樣本太少',len(s),len(o)); return
    d=s.mean()-o.mean(); se=(s.var(ddof=1)/len(s)+o.var(ddof=1)/len(o))**.5; a=np.r_[s,o]
    print(f'{nm:30s} 同向 {len(s):3d} {s.mean():+.3f} (t {s.mean()/s.std(ddof=1)*len(s)**.5:4.1f})  反向 {len(o):3d} {o.mean():+.3f} (t {o.mean()/o.std(ddof=1)*len(o)**.5:4.1f})  差 {d:+.3f} (t {d/se:4.1f})  合起來 {a.mean():+.3f} (t {a.mean()/a.std(ddof=1)*len(a)**.5:4.1f})')
if __name__=='__main__':
    n1=lambda t:t['gap']==1
    print('== 隔天就開盤的晚上（規格要做的那種）'); line('全部',n1)
    for c in('0050','空手','台指','明天才抱0050'): line(' '+c,lambda t,c=c:n1(t) and t['cat']==c)
    line(' 沒看過的＝扣掉 0050 和空手',lambda t:n1(t) and t['cat'] not in('0050','空手'))
    line(' 扣掉 0050',lambda t:n1(t) and t['cat']!='0050')
    print('== 隔天沒開的晚上（週五、連假前；規格不做）'); line('全部',lambda t:not n1(t))
    for c in('0050','空手','台指'): line(' '+c,lambda t,c=c:not n1(t) and t['cat']==c)
    print('== 前後段（隔天就開盤）')
    for a,b in((2017,2021),(2022,2026)):
        line(f'{a}～{b} 全部',lambda t:n1(t) and a<=t['y']<=b)
        for c in('0050','空手','台指'): line(f'  {c}',lambda t,c=c:n1(t) and t['cat']==c and a<=t['y']<=b)
    print('== 前後段（隔天沒開）')
    for a,b in((2017,2021),(2022,2026)): line(f'{a}～{b} 全部',lambda t:not n1(t) and a<=t['y']<=b)
    print('== 台指在 60 日線上／下（隔天就開盤）'); line('線上',lambda t:n1(t) and t['up60']); line('線下',lambda t:n1(t) and not t['up60']); line('線上、不是 0050 那些晚上',lambda t:n1(t) and t['up60'] and t['cat']!='0050')
    print('== 含週五'); line('全部',lambda t:True); line('線上',lambda t:t['up60']); line('線下',lambda t:not t['up60'])
