"""兩個短單的下注大小依 ATR% 調整：高波動 hi%、低波動 lo%（停損一次賠幾 %）。比固定 2%。門檻掃一整排，並做『每年只用以前資料算中位數當門檻』。"""
import warnings; warnings.filterwarnings('ignore')
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/w')
from sz0 import *; from size1 import boot
AP=PA/PC*100; sd=st.set_index('date'); D_=[d for d in sd.index if d in DIX]; I=np.array([DIX[d] for d in D_]); rule=sd.rule.reindex(D_).values; rs=sd.rule_small.reindex(D_).values; yrs=11.53
G=gap10(mask=NOPOS); N=night(mask=NF)
def ov(riskf,hair=0.,sl=.75):
    y=np.zeros(ND)
    for r,s,x,_ in (G,N): y[r]+=riskf(r)*(x-hair*x.mean())/sl
    return y[I]
def s(y): v=np.cumprod(1+y); return '每年%+5.2f%% 日曆夏普%5.2f 回檔%5.1f%%'%(y.sum()/yrs*100,y.sum()/yrs/(y.std()*(len(y)/yrs)**.5),(v/np.maximum.accumulate(np.r_[1,v])[1:]-1).min()*100)
fix=lambda k:(lambda r:np.full(len(r),k)); step=lambda th,hi,lo:(lambda r:np.where(AP[r]>=th,hi,lo))
def avg(f): return np.mean(np.concatenate([f(G[0]),f(N[0])]))*100
print('固定 2%',s(ov(fix(.02)))); print('固定 3%',s(ov(fix(.03))))
for th in (1.,1.1,1.2,1.3,1.4,1.5,1.6,1.8,2.,2.5):
    a=step(th,.03,.015); b=step(th,.03,.01); c=step(th,.03,0.); k=avg(a)/100; print('門檻%.1f%% 高3低1.5 平均%.2f%%'%(th,avg(a)),s(ov(a)),'｜同樣平均的固定',s(ov(fix(k))),'｜高3低0',s(ov(c)))
med=pd.Series(AP).expanding(500).median().shift(1).values; f=lambda r:np.where(AP[r]>=med[r],.03,.015); print('門檻＝以前所有日子的中位數：平均%.2f%%'%avg(f),s(ov(f)),'｜固定同平均',s(ov(fix(avg(f)/100))))
lin=lambda r:np.clip(.02*AP[r]/1.5,.01,.03); print('線性(2 x ATR/1.5，夾 1~3)：平均 {:.2f}'.format(avg(lin)),s(ov(lin)),'｜固定同平均',s(ov(fix(avg(lin)/100))))
# 只用全部日子（和空手無關）檢查：高低波動每筆的夏普
for lab,(r,s_,x,_) in (('早盤 全部日子2011起',gap10(mask=ok)),('夜盤 全部晚上',night())):
    for a,b in ((0,1.2),(1.2,1.5),(1.5,2.),(2.,9)): m=(AP[r]>=a)&(AP[r]<b); print(lab,'ATR%% %.1f～%.1f'%(a,b),'%d筆 平均%+.3f 每筆夏普%.3f t%.1f'%(m.sum(),x[m].mean(),x[m].mean()/x[m].std(),tstat(x[m])))
for nm,base in (('標準',rule),('1.5倍',rs)):
    act=np.abs(base)>0; hb=base-.4*base[act].mean()*act
    for lab,ff in (('固定2%',fix(.02)),('固定3%',fix(.03)),('ATR≥1.5% 3%、其他1.5%',step(1.5,.03,.015)),('線性1～3%',lin),('ATR≥1.5% 4%、其他2%',step(1.5,.04,.02))):
        o=[]
        for h in (.5,1.): q=boot(hb,ov(ff,h),1.,8000,1225,25,7); o.append('優勢剩%d%% 中位%.1f%% 掉35%%:%.1f%%'%(100-100*h,(np.median(q[:,0])**.2-1)*100,(q[:,1]<=-.35).mean()*100))
        print(nm,lab,'｜'.join(o))
