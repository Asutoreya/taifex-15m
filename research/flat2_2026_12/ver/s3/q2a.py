"""規格 2 重寫：L＝(05:00 收盤 − 美股開盤 90 分後的價)/ATR20；|L|>0.4 → 08:45 反著做，停損 0.75 ATR、10:00 出。"""
import sys,pickle; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/ver/s3'); sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/ver/s1'); sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/ver/s2')
from base import *
spx={(r.get('date') or r.get('time')) for r in csv.DictReader(open(S+'world/yahoo_us/y_us_spx.csv'))}; LASTUS=max(spx)
syn=set(int(x) for x in np.load(S+'w/tech/tx1m.npz')['syn'])
def st_(x):
    x=np.asarray(x,float); n=len(x); c=np.cumsum(x); dd=(c-np.maximum.accumulate(np.r_[0,c])[1:]).min(); return f'{n:4d} 筆 勝率 {(x>0).mean()*100:3.0f}% 平均 {x.mean():+.3f} t {x.mean()/x.std(ddof=1)*n**.5:5.2f} 合計 {x.sum():+6.1f} 最大回落 {dd:5.1f}'
def table(start=90,out=600,sl=.75,delay=0,needus=True):
    """每天一列：L、反著做的損益（多、空各算）、狀態。"""
    o=[]
    for i in range(1,N):
        p=prevT.get(i)
        if p is None or i in syn or not np.isfinite(atr[p]): continue
        na,nb=NGT[i]; a,b=DAY[i]
        if nb-na<700 or b-a<200: continue
        ev=dates[p]; d=dates[i]
        if needus and not (ev in spx if ev<=LASTUS else True): continue
        A=atr[p]; k0=(-150 if dst(ev) else -90)+start; m=np.searchsorted(key[na:nb],k0,side='right')+na
        if m>=nb or m<=na: continue
        L=(C[nb-1]-C[m-1])/A; j=np.searchsorted(key[a:b],525+delay,side='right')+a; x=np.searchsorted(key[a:b],out,side='right')+a
        if x-j<5: continue
        r=[]
        for s in(1,-1):
            e=O[j]; pp,w=run(j,x,e,s,sl*A,None); q=C[x-1] if pp is None else pp; r.append(((q/e-1)*s-COST)*e/A)
        s_=st.get(d); why=overnight(ev,d) if s_ else 'x'; flat=bool(s_) and s_['state']=='flat' and int(s_['busy'])==0
        o.append((i,L,r[0],r[1],flat,bool(s_) and s_['state']=='0050' and int(s_['busy'])==0,int(d[:4]),A,O[j],(C[x-1]-O[a])/A,(O[a]-C[nb-1])/A))
    return np.array(o,float)
def fade(t,th=.4,c=1.):
    L=t[:,1]; k=abs(L)>th; r=np.where(L>0,t[:,3],t[:,2])-(c-1)*COST*t[:,8]/t[:,7]; return r[k],t[k]
if __name__=='__main__':
    t=table(); r,q=fade(t); fl=q[:,4]>0; y=q[:,6]
    print('有夜盤的日子',len(t)); print('空手',st_(r[fl])); print('  前段',st_(r[fl&(y<=2021)])); print('  後段',st_(r[fl&(y>=2022)])); print('  2023 以後',st_(r[fl&(y>=2023)])); print('  拿掉最好 5 筆',st_(np.sort(r[fl])[:-5])); r2,q2=fade(t,c=2.); print('  成本加倍',st_(r2[q2[:,4]>0]))
    h=table(sl=.5); r5,q5=fade(h); print('  停損 0.5',st_(r5[q5[:,4]>0]))
    print('全部日子',st_(r)); print('  2022 以前',st_(r[y<=2022])); print('  2023 以後',st_(r[y>=2023])); print('抱 0050',st_(r[q[:,5]>0]),'2022 起',st_(r[(q[:,5]>0)&(y>=2022)]))
    print('延後',{m:round(float((lambda a:a[0][a[1][:,4]>0].mean())(fade(table(delay=m)))),3) for m in(1,3,5,10,15,30)})
    print('逐年（全部）',{int(k):(round(r[y==k].mean(),3),int((y==k).sum())) for k in np.unique(y)}); print('逐年合計（空手）',{int(k):(round(r[fl&(y==k)].sum(),1),int((fl&(y==k)).sum())) for k in np.unique(y)})
    pickle.dump([(dates[int(a[0])],a[1],float(b),a[4]) for a,b in zip(q,r)],open(S+'ver/s3/mine_fade.pkl','wb')); np.save(S+'ver/s3/fade_tab.npy',t)
