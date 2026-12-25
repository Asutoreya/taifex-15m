"""FIN3 帳戶層級：現在（規則＋gap10＋night 線上條件）→ 加 夜盤 0050 同向、加 早盤修正（空手，1% 或 2%）；短單優勢 100%／50%／0% 各算一次。＋40 萬整數口（微台 10 元/點、指數 38,000）。"""
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/prop')
from fin import *
import base_short as bs
sd=pd.read_csv(PK+'state.csv').set_index('date'); get=lambda c:np.nan_to_num(np.array([sd[c].get(d,0.) if d in sd.index else 0. for d in DATES])); RU,RS=get('rule'),get('rule_small')
def arr(x,M): return np.where(M,np.nan_to_num(x),0.)
r_,s_,xg,_=bs.gap10(mask=NOPOS); G=np.zeros(ND); G[r_]=np.nan_to_num(xg); B=N.both(30,.75); NO=arr(N.pnl(N.sig(0.,.15,30,0),B),NF); N5=arr(N.pnl(N.sig(0.,.15,30,1),B),E50); N5a=arr(N.pnl(N.sig(0.,.15,30,0),B),E50); L=(nC[:,-1]-nC[a,u+89])/PA; F_=arr(fade(L,.4,74,sl=.75),FLAT&KN)
def hc(z,h): m=z!=0; return z-np.where(m,(1-h)*z[m].mean(),0.)       # 平均打折、波動不變
def met(r): e=np.cumprod(1+r); y=len(r)/245; return (e[-1]**(1/y)-1)*100,r.mean()/r.std()*245**.5,((e/np.maximum.accumulate(np.r_[1.,e])[1:]).min()-1)*100
def boot(r,n=5000,blk=25,seed=3):
    g=np.random.default_rng(seed); T=1225; k=T//blk+1; s=g.integers(0,len(r)-blk,(n,k)); ix=(s[:,:,None]+np.arange(blk)).reshape(n,-1)[:,:T]; e=np.cumprod(1+r[ix],1); pk=np.maximum.accumulate(np.maximum(e,1.),1); return ((e/pk).min(1)<=.65).mean()*100,(np.median(e[:,-1])**.2-1)*100
def cut(r): m=np.abs(r)>0; return r-.4*r[m].mean()*m      # 主規則優勢打 6 折（重抽用）
if __name__=='__main__':
    C=[('只有規則',()),('現在：gap10＋night',((G,.02),(NO,.02))),('＋夜盤 0050 同向',((G,.02),(NO,.02),(N5,.02))),('＋夜盤 0050 不看方向',((G,.02),(NO,.02),(N5a,.02))),('＋早盤修正 1%（空手）',((G,.02),(NO,.02),(F_,.01))),('＋早盤修正 2%（空手）',((G,.02),(NO,.02),(F_,.02))),('兩個都加（修正 1%）',((G,.02),(NO,.02),(N5,.02),(F_,.01)))]
    D=lambda d:DIX[d]; IX={'2015/6～2018/8':np.arange(D('2015-06-15'),D('2018-08-09')),'2018/8～2026/12':np.arange(D('2018-08-09'),ND),'2017/5～2026/12':np.arange(D('2017-05-16'),ND)}
    for bn,b in (('標準倍數',RU),('小帳戶 1.5 倍',RS)):
        for h in (1.,.5):
            print('==',bn,'短單優勢剩 %d%%'%(h*100))
            for nm,p in C:
                add=sum((hc(z,h)*k/.75 for z,k in p),np.zeros(ND)); r=b+add; o_=[]
                for lab,ix in IX.items(): o_.append(f'{lab} %.1f%%/%.2f/%.1f%%'%met(r[ix]))
                q=boot((cut(b)+add)[D('2015-06-15'):]); print('  ',nm.ljust(18),' ｜ '.join(o_),'｜重抽 5 年（主規則打 6 折）：碰 −35%% %.1f%%、年化中位 %.0f%%'%q)
    print('\n單獨（每年筆數、每年 ATR、2% 時每年佔資金）：')
    y=(ND-D('2017-05-16'))/245
    for nm,z in (('夜盤 0050 同向',N5),('夜盤 0050 不看方向',N5a),('早盤修正 空手',F_),('night 現行',NO),('gap10（2017/5 起）',np.where(KN,G,0))): e=np.cumsum(z); print('  ',nm,'%.1f 筆/年 %+.2f ATR/年 → 2%% 風險 %+.1f%%/年（打對折 %+.1f%%）、最大回落 %.1f ATR（%.1f%%）'%((z!=0).sum()/y,z.sum()/y,z.sum()/y*2.667,z.sum()/y*1.333,(e-np.maximum.accumulate(np.r_[0,e])[1:]).min(),(e-np.maximum.accumulate(np.r_[0,e])[1:]).min()*2.667))
    print('\n40 萬、指數 38,000、微台 10 元/點、停損一次最多 8,000 元（不到 1 口縮成 0.5 ATR，還是不夠就不做）：'); ap=PA/PC; B5=N.both(30,.5)
    for nm,x75,x5_,M in (('夜盤 0050 同向',N.pnl(N.sig(0.,.15,30,1),B),N.pnl(N.sig(0.,.15,30,1),B5),E50),('早盤修正 空手',fade(L,.4,74,sl=.75),fade(L,.4,74,sl=.5),FLAT&KN),('早盤修正 空手（最多 4,000 元＝1%）',fade(L,.4,74,sl=.75),fade(L,.4,74,sl=.5),FLAT&KN)):
        lim=4000 if '1%' in nm else 8000; r=np.flatnonzero(M&np.isfinite(x75)); A_=ap[r]*38000*10; q=np.floor(lim/(.75*A_)); sm=q<1; q5=np.floor(lim/(.5*A_)); q_=np.where(sm,q5,q); v=np.where(sm,x5_[r],x75[r])*A_*q_; print('  ',nm,'%d 筆裡做得到 %d 筆（其中縮停損 %d）；平均 %.1f 口；每年 %+.0f 元（%+.1f%%）；一筆最多賠 %.0f 元'%(len(r),(q_>0).sum(),(sm&(q5>0)).sum(),q_[q_>0].mean(),v.sum()/y,v.sum()/y/4000,-v.min()))
