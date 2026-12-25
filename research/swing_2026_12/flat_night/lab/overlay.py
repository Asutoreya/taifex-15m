"""把各種『空手時的操作』疊到規則帳戶：每個操作都調到年波動 10%（部位×標的），只在指定狀態做。"""
from port1 import *
base=pd.read_pickle('base_acct.pkl'); AL=pickle.load(open('align.pkl','rb')); TWD_=pd.concat([base['old'],base['new']]); TD=TWD_.index
ssn=s.reindex(TD)
def totw(y):
    """美股日期的損益 → 記到下一個台股交易日（05:00 收盤後，台股當天結算）。"""
    j=TD.searchsorted(IX,side='right'); o=np.zeros(len(TD)+1); np.add.at(o,np.minimum(j,len(TD)),np.where(IX>=TD[0],y,0)); return pd.Series(o[:-1],index=TD)
def leg(k,sig,m,tv=.10): R,has,W_=AL[k]; return sleeve(R,W_[sig],k,m)*(tv/.15)
def S(r): v=(1+r).cumprod(); return dict(cagr=(v.iloc[-1]**(252/len(r))-1)*100,sh=r.mean()/r.std()*252**.5,dd=(v/v.cummax().clip(lower=1)-1).min()*100)
def show(nm,add,small=False):
    o=[]
    for seg in('old','new'):
        r=base[seg+('_small' if small else '')]; a=S(r); b=S(r+add.reindex(r.index).fillna(0)); o.append('%s 年化%+5.1f 夏普%+.2f 回檔%+.1f'%(seg,b['cagr']-a['cagr'],b['sh']-a['sh'],b['dd']-a['dd']))
    act=add[add!=0]; q=add; print('%-34s %s｜單獨 夏普%.2f 年%.1f%% 回檔%.1f%%'%(nm,'｜'.join(o),q.mean()/q.std()*252**.5,q.mean()*25200,S(q)['dd']))
if __name__=='__main__':
    real=np.asarray(IX>='2015-06-15'); nofut=(on(IX,s['nofut'].astype(float)).fillna(0).values==1)&real; allm=real
    for nm,k in(('黃金','GLDx'),('那斯達克','IXIC'),('標普','SPX'),('美元指數','DXY'),('美債7-10年','IEF'),('美債20年','TLT')):
        for sg in('抱著|L','站上60日線|L','站上100日線|L','站上200日線|L'):
            for mn,m in(('完全空手',A),('抱0050時',F),('有台指時',FU),('每天',allm)): show(f'{nm} {sg[:-2]} {mn}',totw(leg(k,sg,m)))
