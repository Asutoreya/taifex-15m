"""抱 0050 的日子放大到 k 倍：帳戶真實回測、5 年重抽（主規則 6 折；0050 優勢全留／剩長期水準／歸零），加上加權指數 1997 年起、其他市場的長期檢查。"""
import warnings; warnings.filterwarnings('ignore')
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/w')
from hedge1 import *
from size1 import boot
def stt(x): v=np.cumprod(1+x); return '%5.1f%%/%4.2f/%5.1f%%'%((v[-1]**(245/len(x))-1)*100,x.mean()/x.std()*245**.5,(v/np.maximum.accumulate(np.r_[1,v])[1:]-1).min()*100)
e=(st.state=='0050').values; new=(st.index>='2018-08-09'); ret=st.rule.values*e; w=st.w0050.values[e]; print('0050 日數',e.sum(),'平均權重 %.2f'%w.mean(),'權重=1 的比例 %.0f%%'%((w>=.999).mean()*100)); q=st.rule.values[e]; print('只看抱 0050 的日子：年化 %.1f%% 夏普 %.2f；2015/6～2018/8 夏普 %.2f，2018/8～ %.2f'%(q.mean()*24500,q.mean()/q.std()*245**.5,*(lambda a,b:(a.mean()/a.std()*245**.5,b.mean()/b.std()*245**.5))(st.rule.values[e&~new],st.rule.values[e&new])))
print('換成權重 1 時的日波動年化 %.1f%%'%((q/w).std()*245**.5*100))
for nm,base in (('標準',st.rule.values),('1.5倍',st.rule_small.values)):
    o=base*e; m=base-o; act=np.abs(m)>0; hb=m-.4*m[act].mean()*act
    for k in (0,.5,1,1.5,2,2.5,3):
        l=[]
        for lab,h in (('全留',0.),('剩一半',.5),('歸零',1.)):
            oo=o-h*o[e].mean()*e; z=boot(hb,k*oo,1.,6000,1225,25,7); l.append('%s 中位%4.1f%% 掉35%%:%4.1f%%'%(lab,(np.median(z[:,0])**.2-1)*100,(z[:,1]<=-.35).mean()*100))
        print(nm,'0050×%.1f'%k,'2018/8～',stt((m+k*o)[new]),'2015～18',stt((m+k*o)[~new]),'｜5年：','｜'.join(l))
# 長期：指數在 60 日線上才抱，同一個權重公式 min(cap, 1%/ATR%)，用收盤波動近似 ATR（ATR%≈1.25×日波動）
def lr(x,cap,k=1.,y0='1998'):
    r=x.pct_change(); sd=r.rolling(20).std(); atr=1.25*sd; w=np.minimum(cap,.01/atr); on=(x>x.rolling(60).mean()); p=(on*w*k).shift(1); rr=(p*r-p.diff().abs().fillna(0)*.001)[y0:].dropna(); a=rr[p.reindex(rr.index)>0]; return '有抱%3.0f%% 有抱時夏普%5.2f 全期 %s'%((p.reindex(rr.index)>0).mean()*100,a.mean()/a.std()*245**.5,stt(rr.values))
print('加權指數 1998～2015/6',lr(tw[:'2015-06'],1.)); print('加權指數 2015/6～',lr(tw,1.,y0='2015-06'))
for nm in ('n225','ks11','hsi','sse'): x=rd('yahoo_us/y_as_%s.csv'%nm); print(nm,'1998～',lr(x,1.),'｜2015/6～',lr(x,1.,y0='2015-06'))
for nm in ('spx','ixic'): x=rd('yahoo_us/y_us_%s.csv'%nm); print(nm,'1998～',lr(x,1.))
