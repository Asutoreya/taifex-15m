"""帳戶層級：規則帳戶（標準倍數／小帳戶 1.5 倍）＋ gap10 ＋ night ＋ 新的兩個（夜盤改良、早盤修正）。
口數：停損一次賠資金 risk（預設 2%）；損益(資金%)＝ATR 損益 × risk/停損。整數口：40 萬、微台 10 元/點，無條件捨去（不到 1 口就縮成 0.5 ATR 停損算，還是不夠就不做——這裡直接當不做）。"""
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/prop')
from h1 import *
import base_short as bs, n3 as N
D0=DIX[next(d for d in DATES if d>='2015-06-15')]; IDX=np.arange(D0,ND)
sd=st.set_index('date'); RU=np.array([sd.rule.get(d,0.) if d in sd.index else 0. for d in DATES]); RS=np.array([sd.rule_small.get(d,0.) if d in sd.index else 0. for d in DATES]); RU=np.nan_to_num(RU); RS=np.nan_to_num(RS)
def dayarr(r,x): z=np.zeros(ND); z[r]=np.nan_to_num(x); return z
L90=(nC[:,-1]-nC[a,u+89])/PA; KN=np.array([d>='2017-05-16' for d in DATES])
rg,sg,xg,Rg=bs.gap10(mask=NOPOS); G10=dayarr(rg,xg)
NB=N.both(30,.75); n_old=N.pnl(N.sig(0.,.15,30,0),NB); n_same=N.pnl(N.sig(0.,.15,30,1),NB)
NOLD=np.where(N.PF1,np.nan_to_num(n_old),0)                                         # 現行：空手（隔天日曆日有開）
NSAME_F=np.where(N.PF1,np.nan_to_num(n_same),0); N50=np.where(N.P51,np.nan_to_num(n_same),0)   # 同向：空手／抱0050
fd=fade(L90,.4,74,sl=.75); FF=np.where(FLAT&KN,np.nan_to_num(fd),0); F5=np.where(NOPOS&~FLAT&KN,np.nan_to_num(fd),0)
def met(r): e=np.cumprod(1+r); y=len(r)/245; return (e[-1]**(1/y)-1)*100,r.mean()/r.std()*245**.5,((e/np.maximum.accumulate(np.r_[1.,e])[1:]).min()-1)*100
def p35(r,years=5,n=4000,blk=40,seed=1,lim=-.35):
    g=np.random.default_rng(seed); T=int(245*years); k=T//blk+1; s=g.integers(0,len(r)-blk,(n,k)); ix=(s[:,:,None]+np.arange(blk)).reshape(n,-1)[:,:T]; e=np.cumprod(1+r[ix],axis=1); pk=np.maximum.accumulate(np.maximum(e,1.),axis=1); dd=(e/pk).min(1)-1; return (dd<=lim).mean()*100,np.median(e[:,-1]**(1/years)-1)*100,np.percentile(e[:,-1]**(1/years)-1,10)*100
def combo(base,parts,risk=.02,sl=.75): return base+sum(p for p in parts)*risk/sl
if __name__=='__main__':
    P={'現在（規則＋gap10＋night）':(G10,NOLD),'只有規則':(),'規則＋gap10':(G10,),'加 早盤修正（空手）':(G10,NOLD,FF),'加 早盤修正（空手＋抱0050）':(G10,NOLD,FF,F5),'night 改同向、擴大到抱0050':(G10,NSAME_F,N50),'night 不變、另外抱0050 同向':(G10,NOLD,N50),'兩個都加（night 不變＋抱0050 同向＋修正空手）':(G10,NOLD,N50,FF),'全加（含抱0050 修正）':(G10,NOLD,N50,FF,F5)}
    for bn,B in (('標準倍數',RU),('小帳戶 1.5 倍',RS)):
        for per,ix in (('2017/5～2026/12',np.arange(DIX['2017-05-16'],ND)),('2018/8～2026/12',np.arange(DIX['2018-08-09'],ND)),('2015/6～2018/8',np.arange(D0,DIX['2018-08-09']))):
            print('==',bn,per)
            for k,v in P.items(): r=combo(B,v)[ix] if v else B[ix]; m=met(r); q=p35(r); print('  ',k.ljust(26),'年化 %6.1f%% 夏普 %.2f 最大回檔 %.1f%%｜5 年碰 −35%% 機率 %.1f%%、年化中位 %.0f%%、最差一成 %.0f%%'%(*m,*q))
    print('\n單獨：每年筆數、每年 ATR、佔資金（2%/0.75ATR）'); 
    for n,x,s in (('gap10',G10,'2015-06-15'),('night 現行',NOLD,'2017-05-16'),('night 同向（空手）',NSAME_F,'2017-05-16'),('夜盤同向（抱0050）',N50,'2017-05-16'),('修正（空手）',FF,'2017-05-16'),('修正（抱0050）',F5,'2017-05-16')):
        z=x[DIX[s] if s in DIX else D0:]; y=len(z)/245; k=(z!=0).sum(); e=np.cumsum(z); print('  ',n,'%.1f 筆/年 %+.2f ATR/年 資金 %+.1f%%/年 夏普 %.2f 最大回落 %.1f ATR'%(k/y,z.sum()/y,z.sum()/y*2/.75,z.mean()/z.std()*245**.5,(e-np.maximum.accumulate(np.r_[0,e])[1:]).min()))
    c=pd.DataFrame({'規則':RU,'gap10':G10,'night':NOLD,'夜盤0050':N50,'修正空手':FF,'修正0050':F5}).iloc[DIX['2017-05-16']:]; print('\n每日相關'); print(c.corr().round(2).to_string())
    print('\n現在的 ATR：%.0f 點（%.2f%%），台指 %.0f；40 萬 2%% ÷(0.75ATR×10 元)＝%.2f 口'%(PA[-1],PA[-1]/PC[-1]*100,PC[-1],8000/(.75*PA[-1]*10)))
