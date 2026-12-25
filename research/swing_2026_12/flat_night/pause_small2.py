"""檢查線、暫停線多久會亮一次（含回升 5 個百分點才解除）：真實訊號 81 組鄰近參數、訊號沒用的 60 個世界。先跑 pause_small.py（結果在 /tmp/pause_small.pkl）。"""
import pickle,numpy as np
N,F=pickle.load(open('/tmp/pause_small.pkl','rb')); dd=lambda v:v/np.maximum.accumulate(np.r_[1.,v])[1:]-1
def ev(v,line,re=.05):
    n=0; on=False
    for x in dd(v):
        if not on and x<=line: on=True; n+=1
        elif on and x>line+re: on=False
    return n
def end(v,line,k=252):      # 亮了以後一年帳戶變多少（之後賺回來＝亮錯了）
    d=dd(v); i=np.flatnonzero(d<=line); return None if not len(i) or i[0]+k>=len(v) else v[i[0]+k]/v[i[0]]-1
for lab,G in(('真實訊號 81 組',[q[1] for q in N[1:]]),('訊號沒用 60 個世界',F)):
    for nm,i in(('標準',1),('1.5 倍',2)):
        for L in(-.2,-.25,-.3,-.35,-.4,-.45):
            c=np.array([ev(q[i],L) for q in G]); y=np.array([len(q[i])/252 for q in G]); a=[end(q[i],L) for q in G]; a=np.array([x for x in a if x is not None])
            print('%s %s %d%%：碰過 %2.0f%%、平均每 %s 年亮一次；第一次亮之後一年，帳戶中位 %s'%(lab,nm,L*100,(c>0).mean()*100,'%.1f'%(y.sum()/c.sum()) if c.sum() else '－','%+.0f%%'%(np.median(a)*100) if len(a) else '－'))
