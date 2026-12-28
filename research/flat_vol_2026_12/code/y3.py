"""進場當下知道的特徵和每筆損益的等級相關；打亂特徵、整批取最大 → 校正 p"""
from y0 import *
from vx import VX
from px import _pc
def rk(a): return pd.Series(a).rank().values
sp=pd.read_csv('/home/user/taifex-15m/data/spx_1d.csv'); sp=pd.Series(sp.close.values,index=pd.to_datetime(sp[sp.columns[0]])); so=pd.read_csv(S+'world/yahoo_us/y_us_spx.csv',parse_dates=['date']).set_index('date').close; w=pd.concat([so[so.index<sp.index[0]],sp]); w=w[~w.index.duplicated()].sort_index()
pvd=pd.to_datetime(PREVD); ret=w.pct_change()
SR=ret.reindex(pvd).values                       # 剛結束的那晚美股（早盤單）
SR1=ret.shift(1).reindex(pvd).values             # 前一晚美股（夜盤單進場時已知）
S200=(w/w.rolling(200).mean()-1).shift(1).reindex(pvd,method='ffill').values
AP=PA/PC*100; A5=lag(pd.Series(TR).rolling(5).mean().values)/PA; M20=lag(sma(_pc,20)); r5=(PC/lag(_pc,6)-1)*100/AP; yd=(lag(day_c)-lag(day_o))/PA; yc=(PC-lag(_pc,2))/PA
RNG=lag(TR)/PA; wd=np.array([pd.Timestamp(d).weekday() for d in DATES]); D60=(PC/MA60-1)*100/AP
run=np.zeros(ND)
for i in range(1,ND): run[i]=run[i-1]+1 if NOPOS[i] else 0
gm=np.nanmax(dH[:,:75],1)-np.nanmin(dL[:,:75],1); vm=pd.Series(dV[:,:75].sum(1)); vz=(vm/vm.shift(1).rolling(20).mean()).values
nrng=(np.nanmax(nH,1)-np.nanmin(nL,1))/PA; nmv=(nC[:,-1]-nO[:,0])/PA
def gf(q):
    r,s=q[0],q[1]; p=dC[r,74]
    return {'波動 ATR%':AP[r],'VIX':VX[r],'跳空大小':abs(g[r]),'10點離開盤多遠':s*(p-day_o[r])/PA[r],'10點離夜盤收盤':s*(p-REF[r])/PA[r],'開盤75分振幅':gm[r]/PA[r],'開盤75分量比':vz[r],'做空':-s,'順季線':s*D60[r],'順月線':s*(PC/M20-1)[r]/AP[r],'順前5日':s*r5[r],'順昨天日盤':s*yd[r],'順昨天漲跌':s*yc[r],'順昨晚美股':s*SR[r]/AP[r]*100,'美股幅度':abs(SR[r]),'順夜盤方向':s*nmv[r],'夜盤振幅':nrng[r],'ATR5/20':A5[r],'昨天振幅':RNG[r],'空手第幾天':run[r],'標普離200日線':S200[r],'星期':wd[r]}
u=np.where(DST,390,450); a_=np.arange(ND); P0=nO[a_,u]; P1=nO[a_,u+30]
with np.errstate(all='ignore'):
    pr=np.array([np.nanmax(nH[i,:u[i]])-np.nanmin(nL[i,:u[i]]) for i in range(ND)]); us30=np.array([np.nanmax(nH[i,u[i]:u[i]+30])-np.nanmin(nL[i,u[i]:u[i]+30]) for i in range(ND)])
def nf(q):
    r,s=q[0],q[1]
    return {'波動 ATR%':AP[r],'前晚VIX':pd.Series(VX).shift(1).values[r],'30分幅度':abs(P1-P0)[r]/PA[r],'30分順暢度':(abs(P1-P0)/us30)[r],'做空':-s,'順季線':s*D60[r],'順月線':s*(PC/M20-1)[r]/AP[r],'順前5日':s*r5[r],'順當天日盤':s*yd[r],'順當天漲跌':s*yc[r],'順美股開盤前夜盤':s*((P0-nO[:,0])/PA)[r],'開盤前夜盤振幅':(pr/PA)[r],'順前晚美股':s*SR1[r]/AP[r]*100,'ATR5/20':A5[r],'當天振幅':RNG[r],'標普離200日線':S200[r],'星期':wd[r]}
if __name__=='__main__':
    rng=np.random.default_rng(5); O=np.array([d<'2019' for d in DATES])
    for l,fA,qA,qF in (('早盤',gf,GA,G),('夜盤',nf,NA,N)):
        fa,ff=fA(qA),fA(qF); x,xf=qA[2],qF[2]; e=O[qA[0]]; ks=list(fa); Z=[]; 
        for k in ks: Z.append(rk(np.where(np.isfinite(fa[k]),fa[k],np.nanmedian(fa[k]))))
        Z=np.array(Z); Z=(Z-Z.mean(1)[:,None])/Z.std(1)[:,None]; y=rk(x); y=(y-y.mean())/y.std(); c=Z@y/len(y)
        nul=np.array([abs(Z@rng.permutation(y)/len(y)).max() for _ in range(3000)]); print('==',l,'全部',len(x),'最大相關 95%% 門檻 %.3f'%np.quantile(nul,.95))
        for k,ci in sorted(zip(ks,c),key=lambda t:-abs(t[1])):
            v=fa[k]; m=v>np.nanmedian(v); vf=ff[k]; mf=vf>np.nanmedian(v); cc=lambda mm:np.corrcoef(rk(v[mm]),rk(x[mm]))[0,1]
            print('%-12s 相關%+.3f 校正p%.2f 前%+.2f 後%+.2f | 高半 %+.3f 低半 %+.3f | 空手 高 %d筆%+.3f 低 %d筆%+.3f'%(k,ci,(nul>=abs(ci)).mean(),cc(e),cc(~e),x[m].mean(),x[~m].mean(),mf.sum(),xf[mf].mean(),(~mf).sum(),xf[~mf].mean()))
