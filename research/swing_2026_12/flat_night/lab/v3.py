"""獨立核對：完全空手段『從第一個空手日 08:45 開盤 → 下一個狀態那天 08:45 開盤』抱台指會怎樣；和收盤對收盤的差別（出場當天的賠錢不能算）。"""
import json,numpy as np,pandas as pd,csv
z=np.load('/home/claude/work/tech/tx1m.npz',allow_pickle=True); dates=[str(x) for x in z['dates']]; df=pd.DataFrame({k:z[k] for k in('day','ses','key','o','h','l','c')})
D=df[df.ses==1].groupby('day').agg(o=('o','first'),h=('h','max'),l=('l','min'),c=('c','last')); D.index=[dates[i] for i in D.index]
S={}
for g in('old','new'): S.update(json.load(open(f'/home/claude/work/state_{g}.json')))
def segs(cond,busy_ok=False):
    out=[];cur=[]
    for d in sorted(S):
        if cond(S[d]): cur.append(d)
        elif cur: out.append((cur,d)); cur=[]
    return out
for nm,cond in(('完全空手(不含停損當天)',lambda s:s[0]=='flat' and not s[2]),('抱0050(不含停損當天)',lambda s:s[0]=='0050' and not s[2])):
    for lab,a,b in(('全部','2015','2027'),('2015/6-2018/8','2015','2018-08-09'),('2018/8-','2018-08-09','2027')):
        r=[];n=0;oo=[]
        for cur,nx in segs(cond):
            if not(a<=cur[0]<b): continue
            if cur[0] not in D.index or nx not in D.index: continue
            r.append(D.o[nx]/D.o[cur[0]]-1); n+=len(cur)
            seq=cur+[nx]; oo+=[D.o[seq[i+1]]/D.o[seq[i]]-1 for i in range(len(seq)-1) if seq[i] in D.index and seq[i+1] in D.index]
        r=np.array(r); oo=np.array(oo); print(nm,lab,'段',len(r),'天',n,'開盤到開盤 平均每天%+.3f%% → 年%+.1f%% 夏普%.2f'%(oo.mean()*100,oo.mean()*25200,oo.mean()/oo.std()*252**.5),'段報酬 中位%+.2f%% 賺的段%.0f%%'%(np.median(r)*100,(r>0).mean()*100))
c=D.c.pct_change(); lo=D.l/D.c.shift(1)-1; big=lo[lo<=-.05]; print('盤中最低比昨收低 5% 以上的日子（2015/6 起）'); print([(d,round(v*100,1),round(float(c[d])*100,1),S[d][0],S[d][2],'前一天',S.get(dates[dates.index(d)-1],['?'])[0]) for d,v in big.items() if d in S])
