"""總槓桿上限不變（多單 3 倍、放空 3.125 倍）時，「資金越小越積極、越大越穩」的分段值不值得。用 _x3.pkl。
起始資金 30／50／100／200／400 萬、每月 +2 萬、5 年；世界 A～D 同 c2。多記：還在門檻以下那段最多賠多少錢、等於幾個月的投入。"""
import c2, pickle
from c2 import *
c2.X=X=pickle.load(open(CA+'_x3.pkl','rb')); c2.KS=KS=sorted(X); c2.B=c2.X[1.]
B=c2.B; c2.n=len(B['env']); c2.vol=np.array([B['sig'][max(0,i-60):i].std() if i>20 else B['sig'][:60].std() for i in range(c2.n)]); z_=np.array([np.clip(B['sig'][i]/max(.0015,c2.vol[i]),-4,4) for i in range(20,c2.n)]); c2.MZ=z_.mean()*252**.5; c2.MU0=B['env'].mean()*252
POL={'照規則 ×1':const(1.),'一直 ×1.25':const(1.25),'一直 ×1.5':const(1.5),'<50萬 ×1.25':tier((50,1.25),(None,1.)),'<100萬 ×1.25':tier((100,1.25),(None,1.)),'<100萬 ×1.5':tier((100,1.5),(None,1.)),'<100萬 ×2':tier((100,2.),(None,1.)),
 '<200萬 ×1.25':tier((200,1.25),(None,1.)),'<200萬 ×1.5':tier((200,1.5),(None,1.)),'<100 ×1.5、<300 ×1.25':tier((100,1.5),(300,1.25),(None,1.)),'>300萬 ×0.8':tier((300,1.),(None,.8)),'>500萬 ×0.8':tier((500,1.),(None,.8)),'<100 ×1.25、>500 ×0.8':tier((100,1.25),(500,1.),(None,.8)),'<100 ×1.5、>500 ×0.8':tier((100,1.5),(500,1.),(None,.8))}
def run(w,W0,H=1260,N=4000,pols=POL,add=ADD,D=None):
    D=D or c2.world(w,N,H,ks=KS); out={}
    for p,f in pols.items():
        W,dd,bd,put=simulate(D,W0,f,add); out[p]=dict(p10=np.percentile(W,10),p50=np.median(W),p90=np.percentile(W,90),put=put,lose=100*(W<put).mean(),d35=100*(dd<=-.35).mean(),d50=100*(dd<=-.5).mean(),b35=100*(bd<=-.35).mean(),b50=100*(bd<=-.5).mean(),g1=ce(W,1),g3=ce(W,3),g5=ce(W,5))
    return out
if __name__=='__main__':
    for k in KS:
        r=[]
        for w in 'BCD':
            d=c2.world(w,3000,1260,ks=[k])[k]; v=np.cumprod(1+d.astype(float),1); dd=(v/np.maximum.accumulate(v,1)-1).min(1); r.append('%s 年化中位%5.1f%% 對數%5.1f%% 回檔中位%6.1f%% ≤−35%%:%3.0f%% ≤−50%%:%3.0f%%'%(w,(np.median(v[:,-1])**.2-1)*100,np.log(np.maximum(v[:,-1],1e-6)).mean()*20,np.median(dd)*100,(dd<=-.35).mean()*100,(dd<=-.5).mean()*100))
        print('×%.2f '%k,' ｜ '.join(r))
    for w,nm in (('A','照回測'),('B','打折（訊號剩六成、每年 10% 失效）'),('C','打折＋環境普通（每年 6%）'),('D','訊號沒用＋環境每年 6%')):
        D=c2.world(w,4000,1260,ks=KS); print('\n== 世界',w,nm)
        for W0 in (30,50,100,200,400):
            o=run(w,W0,D=D); b=o['照規則 ×1']
            for p,q in o.items():
                if W0>=200 and p.startswith('<50') or W0>=200 and p.startswith('<100萬') : continue
                print('  %4d萬 %-20s 一成%6.0f 中位%7.0f 九成%8.0f（投入 %d）｜少於投入 %4.1f%% ｜操作回檔 ≤−35%% %3.0f%% ≤−50%% %3.0f%% ｜餘額掉 35%% 以上 %3.0f%% 50%% 以上 %3.0f%% ｜效用 γ1 %+5.1f%% γ3 %+5.1f%% γ5 %+5.1f%%'%(W0,p,q['p10'],q['p50'],q['p90'],q['put'],q['lose'],q['d35'],q['d50'],q['b35'],q['b50'],100*(q['g1']/b['g1']-1),100*(q['g3']/b['g3']-1),100*(q['g5']/b['g5']-1)))
