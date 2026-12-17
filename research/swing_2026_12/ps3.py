"""樣本外：2004～2018/8 用外資現貨買賣超的 z（同算法：5 日合計 ÷ 60 日標準差）當『外資轉空』；另外用 2018 後全部轉空日與全部交易日當大樣本。"""
from ps2 import *
import ood
T0=dict(T); rows={q[0]:q[1:5] for q in ood.tx_old()}
for d,v in T0.items(): rows[d]=v
bars=swing.add_atr([{'d':d,'o':rows[d][0],'h':rows[d][1],'l':rows[d][2],'c':rows[d][3]} for d in sorted(rows)]); T=mk(bars); ix={d:i for i,d in enumerate(T['d'])}
ds=sorted(FS); fs=np.array([FS[d] for d in ds]); s5=np.convolve(fs,np.ones(5),'valid'); ZS={}
for i in range(64,len(s5)): ZS[ds[i+4]]=s5[i]/s5[i-60:i].std()
com=[d for d in ZT if d in ZS]; print('現貨 z 和期貨 z 相關',np.corrcoef([ZT[d] for d in com],[ZS[d] for d in com])[0,1].round(2))
def events(Z,a,b,cool=5):
    """z 由上往下穿過 −1.5 的第一天；隔天開盤放空；下一次 z≥+1.5 隔天＝回補（等於多單訊號）"""
    out=[];last=-99
    for i in range(210,T['n']-3):
        d=T['d'][i]
        if not(a<=d<b) or Z.get(d,0)>-1.5 or i-last<cool: continue
        last=i; x=i+1; nx=next((j+1 for j in range(i+1,T['n']-1) if Z.get(T['d'][j],0)>=1.5),T['n'])
        if nx>x+2: out.append((x,nx))
    return out
def table(ev,Z,lab,show=None):
    R=np.array([[path(T,x,m,nx,Z)[0] for m in MODES] for x,nx in ev]); two=np.array([(T['o'][x]-T['o'][x+2])/T['o'][x]*100 for x,nx in ev])
    print(f"\n== {lab}：{len(ev)} 次；前 2 天平均 {two.mean():+.2f}%（勝率 {(two>0).mean():.0%}）；續抱全部 "+' '.join(f'{m}{v:+.2f}' for m,v in zip(MODES,R.mean(0))))
    fl={k:np.array([bool(f(T['d'][x+1])) for x,nx in ev]) for k,f in CND.items()}; fl.update({k:np.array([bool(f(T,x+1)) for x,nx in ev]) for k,f in TC.items()})
    res={}
    for k,f in fl.items():
        if f.sum()>=5:
            m=R[f].mean(0); se=R[f].std(0,ddof=1)/f.sum()**.5; res[k]=(int(f.sum()),m,m/se)
            if show is None or k in show: print(f"{k:22s} {f.sum():4d}  "+' '.join(f'{v:+6.2f}' for v in m)+'  t '+' '.join(f'{v:+5.1f}' for v in m/se))
    return res
if __name__=='__main__':
    print('    ',MODES)
    a=table(events(ZS,'2004-08-01','2018-08-01'),ZS,'樣本外 2004～2018/7，現貨外資 z')
    b=table(events(ZT,'2018-08-09','2026-12-18'),ZT,'2018/8 後全部期貨 z 轉空（不管有沒有多單）')
    c=table(events(ZS,'2018-08-09','2026-12-18'),ZS,'2018/8 後，現貨外資 z')
