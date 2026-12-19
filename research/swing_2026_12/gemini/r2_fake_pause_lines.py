"""假訊號 1998～2026：各種暫停線第一次被碰到那天，帳戶已經回檔多少（之後空手＝全期回檔就停在那）。"""
import sys; sys.path.insert(0,'/home/claude/work/st')
exec(open('t4.py').read().split("VAR=[")[0].replace("print('=====')",""))
import pickle
print('=====')
def run(seed):
    SG.LIVE_START=START; R_=SG.run_rules(TXS,LB.SX,fake(seed),{},{},wrap(mkf(True,True),'fake','half'))
    v=account(R_,TXS,cap=4e6,mult=10.,start=START,post_k=1.25); D=[x[0] for x in v]; e=np.array([x[1] for x in v])
    dd=e/np.maximum.accumulate(e)-1
    tr=sorted([(t['exitDate'],t['wR']) for t in R_['txL'][1]])
    return D,dd,tr
res=[]
for s in range(60):
    D,dd,tr=run(s); hit={}
    c=hi=0.; st_=0
    for d,w in tr:
        c+=w; hi=max(hi,c); st_=st_+1 if w<0 else 0
        for L in (2,2.5,3,4):
            if ('R',L) not in hit and hi-c>L: hit[('R',L)]=d
        if ('S',6) not in hit and st_>=6: hit[('S',6)]=d
    for L in (.2,.25,.3,.35,.4):
        k=np.argmax(dd<=-L) if (dd<=-L).any() else None
        if k is not None: hit[('E',L)]=D[k]
    out={}
    for key,d in hit.items():
        i=min(bisect.bisect_left(D,d),len(D)-1); out[key]=(dd[:i+1].min()*100,D[i])
    res.append((dd.min()*100,out))
pickle.dump(res,open('/tmp/rf2.pkl','wb'))
full=np.array([r[0] for r in res])
print(f'不暫停：全期最大回檔 中位 {np.median(full):.1f}% 最差 10% {np.percentile(full,10):.1f}%')
for key in [('R',2),('R',2.5),('R',3),('R',4),('S',6),('E',.2),('E',.25),('E',.3),('E',.35),('E',.4)]:
    x=[r[1][key][0] for r in res if key in r[1]]
    if not x: continue
    lab={'R':f'累積 R 從高點掉 {key[1]}R','S':'連虧 6 筆','E':f'帳戶從高點 −{key[1]*100:.0f}%'}[key[0]]
    print(f'{lab}：{len(x)}/60 條路徑會碰到；碰到那天帳戶回檔 中位 {np.median(x):.1f}%、最差 10% {np.percentile(x,10):.1f}%')
