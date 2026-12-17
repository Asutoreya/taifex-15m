"""改動的完整搜尋空間（全部記入多重檢定），輸出每日報酬矩陣。"""
from sl import *
import itertools, time
REL=[('不補',{})]+[(f'補{b}{"鎖本" if l else ""}',dict(mode=1,band=b,addR=0,lock=l)) for b in(.05,.1,.15,.2) for l in(0,1)]
SLV=[('全額',SW0,1.),('不抱',SW0,0.),('半',SW0,.5)]+[(f'波動{x}',vs(x),1.) for x in(.0075,.01,.0125,.015,.0175)]+[('偏空1天不抱',bear(1),1.),('偏空5天不抱',bear(5),1.)]+[(f'均線{m}',mak(m),1.) for m in(40,80,100)]+[('波動.01到1.5倍',vs(.01,1.5),1.),('波動.015到2倍',vs(.015,2.),1.)]
LEV=[(f'槓{l}/{r}',dict(lmax=l,risk=r)) for l in(2,2.5,3) for r in(.1,.125,.15,.2)]
SMs=[(f'空{s}',dict(sm=s)) for s in(.5,.75,1)]
EXs=[('停損現行',{}),('1R後2.5ATR',dict(trg=1,tr2=2.5)),('3R後2ATR',dict(trg=3,tr2=2)),('2R出1/3',dict(tpR=2,tpf=.33))]
BRK=[('無煞車',{}),('回檔10%減半',dict(ddx=.1,ddf=.5))]
def build(**extra):
    names=[];R=np.empty((len(REL)*len(SLV)*len(LEV)*len(SMs)*len(EXs)*len(BRK),S1-S0),np.float32);i=0
    for (a,ka),(b,w,sw),(c,kc),(d,kd),(e,ke),(f,kf) in itertools.product(REL,SLV,LEV,SMs,EXs,BRK):
        kw=dict(ka,**kc,**kd,**ke,**kf,**extra); kw['sw']=sw
        R[i]=ret(run(SW=w,**kw)); names.append((a,b,c,d,e,f)); i+=1
    return names,R
BASE=('不補','全額','槓2.5/0.15','空1','停損現行','無煞車')
PK=('補0.1','波動0.01','槓2.5/0.15','空1','停損現行','無煞車')
if __name__=='__main__':
    t=time.time(); names,R=build(); print(len(names),round(time.time()-t,1),'秒'); np.save('R.npy',R); json.dump(names,open('names.json','w'),ensure_ascii=False)
    sh=R.mean(1)/R.std(1,ddof=1)*252**.5; b=names.index(BASE); k=names.index(PK)
    print('現行',sh[b],'排名',(sh>sh[b]).sum()+1,'; 建議',sh[k],(sh>sh[k]).sum()+1,' 最高',sh.max(),names[int(sh.argmax())],'中位',np.median(sh),'標準差',sh.std())
    # 每個旋鈕的平均效果（其他全部固定相同）
    W=np.log1p(R).sum(1)*252/R.shape[1]*100
    A_=np.array(names,dtype=object)
    for c,lab in enumerate(('補槓桿','0050','槓桿/風險','放空','出場','煞車')):
        print(lab,{v:(round(float(sh[A_[:,c]==v].mean()),2),round(float((np.exp(W[A_[:,c]==v]/100).mean()-1)*100),1)) for v in dict.fromkeys(A_[:,c])})
