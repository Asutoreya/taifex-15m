"""避險三腳放進整個帳戶：永遠抱 vs 只在台股季線下（規則沒有台指單）才抱 vs 只在完全空手抱；波動 10%／20%；整口；5 年 −35% 機率。"""
import warnings; warnings.filterwarnings('ignore')
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/w')
from hedge1 import *; from size1 import boot
D=sleeve()['2001':]; r=D.sum(axis=1); b=below.reindex(r.index,method='ffill').fillna(False).astype(bool)
print('2001～ 季線上',s(r[~b])); print('2001～ 季線下',s(r[b]))
# 差異是不是湊巧：把「季線下」標籤整段平移，看夏普差
sh=lambda q:q.mean()/q.std()*252**.5; real=sh(r[b])-sh(r[~b]); rng=np.random.default_rng(1); v=b.values; fk=np.array([ (lambda m: sh(r[m])-sh(r[~m]))(np.roll(v,k)) for k in rng.integers(200,len(v)-200,2000)]); print('季線下−季線上 夏普差 %.2f，平移標籤 p=%.3f'%(real,(fk>=real).mean()))
for y0,y1 in (('2001','2006'),('2007','2011'),('2012','2016'),('2017','2021'),('2022','2026')): q=r[y0:y1]; m=b[y0:y1]; print(y0,y1,'下',round(sh(q[m]),2),'上',round(sh(q[~m]),2))
# 其他市場當「台股」：各國指數自己的季線下（同一組三腳）
for nm in ('spx','ixic','sox'):
    x=rd('yahoo_us/y_us_%s.csv'%nm); m=(x<x.rolling(60).mean()).shift(1).reindex(r.index,method='ffill').fillna(False).astype(bool); print(nm,'季線下',round(sh(r[m]),2),'季線上',round(sh(r[~m]),2))
for nm in ('n225','ks11','hsi'):
    x=rd('yahoo_us/y_as_%s.csv'%nm); m=(x<x.rolling(60).mean()).shift(1).reindex(r.index,method='ffill').fillna(False).astype(bool); print(nm,'季線下',round(sh(r[m]),2),'季線上',round(sh(r[~m]),2))
ru=st.rule; rs=st.rule_small; al=lambda x:x.reindex(st.index).fillna(0).values; rr=al(r); f=(st.state=='flat').values; fb=f|(st.state.isin(['0050']).values&False)
def stt(x): v=np.cumprod(1+x); return '年化%5.1f%% 夏普%4.2f 回檔%5.1f%%'%((v[-1]**(245/len(x))-1)*100,x.mean()/x.std()*245**.5,(v/np.maximum.accumulate(np.r_[1,v])[1:]-1).min()*100)
new=st.index>='2018-08-09'
for nm,base in (('標準',ru.values),('1.5倍',rs.values)):
    act=np.abs(base)>0; hb=base-.4*base[act].mean()*act
    for lab,o in (('沒有',0*rr),('永遠抱 10%',rr),('只在空手抱 10%',rr*f),('只在空手抱 20%',2*rr*f),('永遠 10%＋空手 20%',rr*(1+f)),('永遠 15%',1.5*rr)):
        q=boot(hb,np.asarray(o,float),1.,8000,1225,25,7); print(nm,lab.ljust(12,'　'),'2018/8起',stt((base+o)[new]),'｜2015/6～2018/8',stt((base+o)[~new]),'｜5年(主規則6折) 中位%.1f%% 掉35%%:%.1f%%'%((np.median(q[:,0])**.2-1)*100,(q[:,1]<=-.35).mean()*100))
