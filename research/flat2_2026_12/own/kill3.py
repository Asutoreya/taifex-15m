"""合計停用線上線前的檢查（用線上程式 tools/gap10.py 的 both()）：
1. 真的 2015/6～2026/12 每一筆依先後餵進 both()：各種資金會不會誤停（指數照當時點位、和放大到現在的波動各算一次）。
2. 隨機重抽：只有各自 5 ATR／只有合計 15%／兩種都用，誤停機率、全部停下來時賠掉多少。
3. 重抽用的快速算法和 both() 逐筆對帳。"""
import sys,io,contextlib; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/w')
with contextlib.redirect_stdout(io.StringIO()): from sz0 import *
sys.path.insert(0,'/home/user/taifex-15m/tools')
sys.modules.pop('gap10',None); import importlib; G=importlib.import_module('gap10'); assert G.__file__.startswith('/home/user/taifex-15m/tools'), G.__file__
from numba import njit,prange
import base_short as B
def rows():
    out=[]
    for i,(f,m) in enumerate(((B.gap10,NOPOS),(B.night,NF))):
        a,b=f(mask=m,sl=.75),f(mask=m,sl=.5); assert (a[0]==b[0]).all()
        for r,x,y in zip(a[0],a[2],b[2]): out.append((DATES[r] if i==0 else str(PREVD[r])[:10],i,float(PA[r]),float(PA[r]/PC_[r]),float(x),float(y)))
    return out
PC_=np.r_[np.nan,day_c[:-1]] if 'day_c' in globals() else np.array([dC[i,ENDC[i]] for i in range(ND)])
R=rows(); print('實際歷史：早盤單 %d 筆、夜盤單 %d 筆'%(sum(x[1]==0 for x in R),sum(x[1]==1 for x in R)))
def sig(mode,since='2000'):
    L=[[],[]]
    for d,i,a,ap,x,y in R:
        if d>=since: L[i].append([d,a if mode=='real' else ap*38306,x,y])
    return {'tx':{'atr':1416.2},'gap10':{'live':L[0]},'night':{'live':L[1]}}
for mode,lab in (('real','照當時的點數'),('now','點數放大到現在的指數（38,306）')):
    print(lab,'  '.join('%d 萬：%d 筆、最多賠 %.1f%%%s'%(c/1e4,b['n'],-100*b['maxDD'],'（停用）' if b['stop'] else '') for c in (3e5,4e5,6e5,1e6,3e6) for b in (G.both(sig(mode),c),)))
# ---- 重抽：40 萬、現在的波動、1 口、0.5 ATR 停損（1 ATR＝3.54%）；和不受整數口影響（0.75 ATR、停損一次 2%）
@njit(parallel=True,cache=True)
def sim(xg,xn,pg,u,T,n,mode,seed):
    """mode 1＝只有各自 5 ATR、2＝只有合計 15%、3＝兩種都用。回傳 [全部停的時間(-1＝沒停), 早盤停, 夜盤停, 從高點賠最多(到全部停為止), 累計]"""
    o=np.empty((n,5))
    for p in prange(n):
        np.random.seed(seed+p); c=0.;pk=0.;md=0.;cc=np.zeros(2);pp=np.zeros(2);off=np.zeros(2);end=-1.
        for t in range(T):
            i=0 if np.random.random()<pg else 1; x=xg[np.random.randint(len(xg))] if i==0 else xn[np.random.randint(len(xn))]
            if off[i]>0: continue
            c+=x*u; pk=max(pk,c); md=min(md,c-pk); cc[i]+=x; pp[i]=max(pp[i],cc[i])
            if mode!=2 and cc[i]-pp[i]<=-5+1e-9: off[i]=t+1
            if mode!=1 and c-pk<=-.15+1e-9: off[:]=np.where(off>0,off,t+1)
            if off.min()>0: end=t+1; break
        o[p]=np.array([end,off[0],off[1],md,c])
    return o
P=[np.array([x[4+k] for x in R if x[1]==i]) for i in (0,1) for k in (0,1)]; g75,g50,n75,n50=P; ng,nn=len(g75)/11.5,len(n75)/9.6; pg=ng/(ng+nn); N=int(round((ng+nn)*5))
print('每年約 %.0f＋%.0f 筆，5 年 %d 筆'%(ng,nn,N))
for lab,a,b,u in (('40 萬、現在的波動、1 口（停損 0.5 ATR）',g50,n50,1416.2*10/4e5),('不受整數口影響（停損 0.75 ATR＝帳戶 2%）',g75,n75,.02/.75)):
    print(lab)
    for nm,h in (('優勢照回測',0.),('優勢剩一半',.5),('沒有優勢',1.),('變成反方向（每筆 −0.05 ATR）',9.)):
        x,y=(a-a.mean()-.05,b-b.mean()-.05) if h==9 else (a-h*a.mean(),b-h*b.mean()); o=[]
        for mode in (1,2,3):
            z=sim(x,y,pg,u,N,40000,mode,7); s=z[:,0]>0; anyoff=(z[:,1]>0)|(z[:,2]>0)
            o.append('%s 有停過 %2.0f%%、全部停 %2.0f%%、從高點賠最多：中位 %.0f%%、最差 5%% %.0f%%'%({1:'只有各自 5 ATR',2:'只有合計 15%',3:'兩種都用'}[mode],anyoff.mean()*100,s.mean()*100,-100*np.median(z[:,3]),-100*np.percentile(z[:,3],5)))
        print('  ',nm); [print('      ',k) for k in o]
# ---- 沒有優勢、一直做下去（20 年）：全部停下來時賠多少
for lab,a,b,u in (('40 萬、現在的波動、1 口',g50,n50,1416.2*10/4e5),):
    x,y=a-a.mean()-.05,b-b.mean()-.05
    for mode in (1,2,3):
        z=sim(x,y,pg,u,int((ng+nn)*30),20000,mode,3); s=z[:,0]>0; print('一直賠（每筆 −0.05 ATR）做到全部停：',{1:'只有各自 5 ATR',2:'只有合計 15%',3:'兩種都用'}[mode],'%.0f%% 停了，停下來時從高點賠 中位 %.1f%%、最差 5%% %.1f%%，%.1f 年'%(s.mean()*100,-100*np.median(z[s,3]),-100*np.percentile(z[s,3],5),np.median(z[s,0])/(ng+nn)))
# ---- 快速算法 vs 線上 both()：隨機 300 串
rng=np.random.default_rng(5); bad=0
for t in range(300):
    L=[[],[]]; c=pk=md=0.; cc=[0.,0.];pp=[0.,0.];off=[False,False]
    for j in range(int(rng.integers(1,200))):
        i=int(rng.random()>pg); k=int(rng.integers(len(g50) if i==0 else len(n50))); d='%04d-%02d-%02d'%(2027+j//336,j//28%12+1,j%28+1); a_=float(rng.choice([400,900,1416.2,2000])); xx,yy=(float(g75[k]),float(g50[k])) if i==0 else (float(n75[k]),float(n50[k])); L[i].append([d,a_,xx-.1,yy-.1])
        if off[i]: continue
        q,s_=G.size(4e5,a_)
        if q: c+=(yy-.1 if s_==.5 else xx-.1)*a_*10*q/4e5; pk=max(pk,c); md=min(md,c-pk)
        cc[i]+=yy-.1; pp[i]=max(pp[i],cc[i]); off[i]=cc[i]-pp[i]<=-5
    b=G.both({'tx':{'atr':1416.2},'gap10':{'live':L[0]},'night':{'live':L[1]}},4e5); bad+=abs(b['maxDD']-md)>1e-4 or b['stop']!=(md<=-.15+1e-9)
print('和 both() 逐串對帳：300 串，不一樣的 %d 串'%bad)
