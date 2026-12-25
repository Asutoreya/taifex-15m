"""整個帳戶的總表：規則帳戶（標準／1.5 倍）＋各種空手單組合。真實回測兩段＋5 年重抽（主規則優勢打 6 折、短單優勢打對折／歸零）。"""
import warnings; warnings.filterwarnings('ignore')
import sys,io,contextlib; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/w')
with contextlib.redirect_stdout(io.StringIO()): from size1 import *; from rev1 import rev
AP=PA/PC; OLDm=np.array([d<'2018-08-09' for d in D_]); NEWm=~OLDm; yr_=np.array([int(d[:4]) for d in D_])
def tr(kind,mask=None,**k):
    if kind=='g': r,s,x,_=gap10(mask=NOPOS if mask is None else mask,sl=.75)
    elif kind=='n': r,s,x,_=night(mask=NF if mask is None else mask,sl=.75)
    else: r,s,x=rev(mask=NOPOS if mask is None else mask,sl=.75,**k)[:3]
    return r,x/.75
def day(parts,hair=0.):
    y=np.zeros(ND)
    for (r,x),risk in parts: np.add.at(y,r,(risk(r) if callable(risk) else risk)*(x-hair*x.mean()))
    return y[I]
tier=lambda hi,lo,th=.015:(lambda r:np.where(AP[r]>=th,hi,lo))
def S1(r): v=np.cumprod(1+r); n=len(r)/245; return '%6.1f%% 夏普%.2f 回檔%6.1f%%'%((v[-1]**(1/n)-1)*100,r.mean()/r.std()*245**.5,(v/np.maximum.accumulate(np.r_[1,v])[1:]-1).min()*100)
def S0(r,m=None): 
    r=r if m is None else r[m]; e=np.cumsum(r); return '單獨 每年%+5.1f%% 夏普%.2f 回檔%5.1f%% 最差日%.1f%%'%(r.mean()*245*100,r.mean()/r.std()*245**.5,(e-np.maximum.accumulate(np.r_[0,e])[1:]).min()*100,r.min()*100)
if __name__=='__main__':
    G,N=tr('g'),tr('n'); R35,R50=tr('r',th=.35,ex=74),tr('r',th=.5,ex=74); T=tier(.03,.015)
    C=[('不做短單',[]),('早盤＋夜盤 2%（現在的規則）',[(G,.02),(N,.02)]),('早盤＋夜盤 3%/1.5%',[(G,T),(N,T)]),('＋逆勢(.5) 2%',[(G,.02),(N,.02),(R50,.02)]),('＋逆勢(.35) 1%',[(G,.02),(N,.02),(R35,.01)]),('三招 3%/1.5%',[(G,T),(N,T),(R50,T)])]
    for lab,p in C:
        d=day(p); print('%-22s'%lab,S0(d) if p else ''); print('    標準 新段',S1((rule+d)[NEWm]),'｜舊段',S1((rule+d)[OLDm]),'｜1.5倍 新段',S1((rs+d)[NEWm]),'｜舊段',S1((rs+d)[OLDm]))
    for nm,base in (('標準',rule),('1.5倍',rs)):
        act=np.abs(base)>0; hb=base-.4*base[act].mean()*act
        for lab,p in C:
            o=[]
            for h in ((.5,1.) if p else (0.,)): q=boot(hb,day(p,h),1.,6000,1225,25,7); o.append('短單優勢剩%3d%%：中位%5.1f%% 掉35%%機率%5.1f%%'%(100-100*h,(np.median(q[:,0])**.2-1)*100,(q[:,1]<=-.35).mean()*100))
            print(nm,'%-22s'%lab,'｜'.join(o))
