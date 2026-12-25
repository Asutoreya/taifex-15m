import pickle,numpy as np,pandas as pd
R=pickle.load(open('/tmp/claude-0/s/639170154110/scratchpad/w/nbflat.pkl','rb')); yrs={'old':3.15,'new':8.37}
def s(r): r=np.array(r); v=np.cumprod(1+r); return '每年%+5.1f%% 夏普(空手日)%5.2f 回檔%6.1f%%'%(r.sum()/Y*100,r.mean()/(r.std()+1e-12)*245**.5,(v/np.maximum.accumulate(np.r_[1,v])[1:]-1).min()*100)
S={}
for p,k,o in R:
    if k: continue
    l=[]
    for seg in('old','new'): Y=yrs[seg]; r=[x[1] for x in o[seg]]; S.setdefault(seg,{})[p]=pd.Series(r,index=[x[0] for x in o[seg]]); l.append('%s 有部位%3.0f%% %s'%(seg,np.mean([x[2] for x in o[seg]])*100,s(r)))
    print(p,'｜'.join(l))
for lab,f in (('4、6 天 1.5',lambda p:p[0] in(4,6) and p[2]==1.5),('3～10 天全部',lambda p:p[1]==60 and p[0]!=5),('4～8 天全部',lambda p:p[1]==60 and p[0] in(4,6,7,8)),('5 天鄰近門檻／視窗',lambda p:p[0]==5)):
    l=[]
    for seg in('old','new'): Y=yrs[seg]; l.append(seg+' '+s(pd.concat([v for p,v in S[seg].items() if f(p)],axis=1).mean(axis=1).values))
    print('平均',lab,'｜'.join(l))
fk=[]
for p,k,o in R:
    if k: fk.append([p[0],k]+[sum(x[1] for x in o[s_])/yrs[s_]*100 for s_ in('old','new')])
f=pd.DataFrame(fk,columns=['天數','錯開','old每年%','new每年%']); print('假訊號 4、6 天：',f.groupby('天數')[['old每年%','new每年%']].describe().round(1).to_string())
