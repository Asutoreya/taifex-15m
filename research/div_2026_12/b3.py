"""B3 三腳放進整個帳戶：真實訊號（新舊兩段）和訊號變弱／失效的世界；波動 0～30%；美國日期對到下一個台指交易日。"""
import sys; sys.argv=['x']
from a5h import hit
from a1 import *
import legs as G, pandas as pd
def tow(s,ds):
    s=s.dropna(); ix=pd.to_datetime(ds); j=ix.searchsorted(s.index,side='right'); o=np.zeros(len(ix)); k=(j<len(ix))&(s.index>=ix[0]-pd.Timedelta(days=4)); np.add.at(o,j[k],s.values[k]); return o
F3={'公債':G.three().sum(axis=1),'殖利率':G.three(bond='yield').sum(axis=1)}; LG=G.three()
D=pickle.load(open('/tmp/w/a1.pkl','rb')); W=pickle.load(open('/tmp/w/a2.pkl','rb'))
dn=[b['d'] for b in T2 if S0<=b['d']<=END]; dd_=[b['d'] for b in TXS if b['d']>='2000-01-04']; TV=(0,.05,.1,.15,.2,.3)
if __name__=='__main__':
    for seg in('old','new'):
        ds=D[seg,5][1]; r=D[seg,5][0]; t=(D[seg,4][0]+r+D[seg,6][0])/3
        for b in F3:
            x=tow(F3[b],ds); print(seg,b,'三腳自己',f3(x),'和規則相關 %.2f'%np.corrcoef(x,r)[0,1]); print('   ',' ｜ '.join('波動%d%% %s'%(v*100,f3(r+x*v/.1)) for v in TV))
        print('    每腳加到規則（各自波動 5.8%）',{c:f3(r+tow(LG[c],ds)) for c in LG}); print('    和規則相關',{c:round(np.corrcoef(tow(LG[c],ds),r)[0,1],2) for c in LG})
    ds=D['old',5][1]+D['new',5][1]; r=np.r_[D['old',5][0],D['new',5][0]]; x=tow(F3['公債'],ds); n=len(r)//5; wr=np.add.reduceat(r,np.arange(0,n*5,5))[:n]; wx=np.add.reduceat(x,np.arange(0,n*5,5))[:n]
    k=wr<np.percentile(wr,5); print('規則最差 5%% 的週（平均 %.1f%%），三腳平均 %.2f%%，其他週 %.2f%%，賺的比例 %.0f%%'%(wr[k].mean()*100,wx[k].mean()*100,wx[~k].mean()*100,(wx[k]>0).mean()*100))
    tx={b['d']:b['c'] for b in T2}; q=sorted(tx); tr=np.array([tx[d]/tx[q[q.index(d)-1]]-1 for d in ds]); k=tr<-.04; print('台指單日跌 4%% 以上 %d 天，三腳當天平均 %.2f%%，前後 5 天合計 %.2f%%'%(k.sum(),x[k].mean()*100,np.mean([x[max(0,i-2):i+3].sum() for i in np.flatnonzero(k)])*100))
    v=np.cumprod(1+r); pk=np.maximum.accumulate(v); dd=v/pk-1; e=[]; m=dd.copy()
    for _ in range(8):
        i=int(m.argmin()); a=int(np.flatnonzero(v[:i+1]==pk[i])[-1]); z=next((j for j in range(i,len(v)) if v[j]>=pk[i]),len(v)-1); e.append((ds[a],ds[i],dd[i]*100,(np.prod(1+x[a+1:i+1])-1)*100)); m[a:z+1]=0
    print('規則最大的 8 次回檔，那段時間三腳（波動10%）賺賠：'); [print('   %s～%s 規則 %.1f%% 三腳 %+.1f%%'%y) for y in e]
    for kind,nm,dx in(('half','一半有效',dn),('q1','1/4有效',dn),('dead','沒用',dd_)):
        S_w=[w for k,w in W if k==kind]
        for b in F3:
            for hc,hn in((0,'照歷史'),(1,'三腳只有一半好')):
                x=tow(F3[b],dx); x=x-hc*.5*x.mean(); o=[]
                if b=='殖利率' and hc: continue
                for v in TV: q=np.array([[*S_(w[2]+x*v/.1),hit(w[2]+x*v/.1,-.25),hit(w[2]+x*v/.1,-.35)] for w in S_w]); o.append('%d%%: %.0f/%.2f/%.0f/%.0f/%.0f'%(v*100,*np.median(q[:,:3],0),*q[:,3:].mean(0)))
                print(nm,b,hn,'〔年化/夏普/回檔/5年-25%/5年-35%〕',' ｜ '.join(o))
