"""出場、進場時間、分批：全部日子和空手日；賠錢年數、最差年、每年夏普"""
from y0 import *
AP=PA/PC*100
@njit(cache=True)
def walk2(O,H,L,C,row,ent,end,side,a,sl,tp,be,tr):
    """be：賺到 be ATR 後停損移到成本；tr：從最高點回落 tr ATR 出場（用前一分鐘為止的高點）。0＝不用"""
    n=len(row); out=np.full(n,np.nan)
    for k in range(n):
        r=row[k]; i=ent[k]; s=side[k]; e=O[r,i]; A=a[k]; st=e-s*sl*A; tg=e+s*tp*A; best=e; x=np.nan
        if not np.isfinite(e): continue
        for j in range(i,end[k]+1):
            if j>i:
                if s*(O[r,j]-st)<=0: x=O[r,j]; break
                if tp>0 and s*(O[r,j]-tg)>0: x=O[r,j]; break
            lo=L[r,j] if s>0 else H[r,j]; hi=H[r,j] if s>0 else L[r,j]
            if s*(lo-st)<=0: x=st; break
            if tp>0 and s*(hi-tg)>=.00003*e: x=tg; break
            if s*(hi-best)>0: best=hi
            if be>0 and s*(best-e)>=be*A and s*(e-st)>0: st=e
            if tr>0 and s*(best-s*tr*A-st)>0: st=best-s*tr*A
        else: x=np.nan
        if not np.isfinite(x): out[k]=1e9
        else: out[k]=s*(x-e)
    return out
def g2(th=.2,k=74,sl=.75,tp=1.5,be=0.,tr=0.,end=None,mask=ok,m=0.):
    p=dC[:,k]; s=np.where((abs(g)>th)&((p-day_o)*np.sign(g)>m*PA),np.sign(g),0); r=np.flatnonzero(mask&ok&(s!=0)&np.isfinite(dO[:,k+1])); e=np.full(len(r),k+1); en=ENDC[r] if end is None else np.minimum(ENDC[r],end); s=s[r].astype(np.int64)
    x=walk2(dO,dH,dL,dC,r,e,en,s,PA[r],sl,tp,be,tr); E=dO[r,k+1]; h=x>1e8; x[h]=(s*(dC[r,en]-E))[h]; return r,s,x/PA[r]-COST*E/PA[r]
U=np.where(DST,390,450); a_=np.arange(ND)
def n2(th=.15,mm=30,sl=.75,tp=0.,be=0.,tr=0.,ex='open',mask=None):
    p0=nO[a_,U]; p1=nO[a_,U+mm]; X=(p1-p0)/PA; s=np.where(abs(X)>th,np.sign(X),0); M=HASN&np.isfinite(X)&(s!=0)
    if mask is not None: M&=mask
    r=np.flatnonzero(M); s=s[r].astype(np.int64); en=np.full(len(r),839) if ex in('open','night') else U[r]+390+(-1 if 1 else 0) if ex=='usclose' else np.full(len(r),540+ex); en=np.maximum(np.minimum(en,839),(U+mm)[r]+1)
    x=walk2(nO,nH,nL,nC,r,(U+mm)[r],en,s,PA[r],sl,tp,be,tr); E=nO[r,(U+mm)[r]]; h=x>1e8; q=day_o[r] if ex=='open' else nC[r,en]; x[h]=(s*(q-E))[h]; return r,s,x/PA[r]-COST*E/PA[r]
def ys(q,y0,y1=2026): v=pd.Series(q[2]).groupby(YR[q[0]]).sum().reindex(range(y0,y1+1)).fillna(0); return v
def line(l,qa,qf,y0):
    a=ys(qf,y0); b=ys(qa,2011 if y0==2015 else y0); x=qa[2]; f=qf[2]
    print('%-26s 全部 %d筆 %+.3f t%.1f 賠%d年 最差%.1f 年夏普%.2f | 空手 %d筆 %+.3f t%.1f 賠%d年 最差%.1f 年夏普%.2f | '%(l,len(x),x.mean(),tstat(x),(b<0).sum(),b.min(),b.mean()/b.std(),len(f),f.mean(),tstat(f),(a<0).sum(),a.min(),a.mean()/a.std()),' '.join('%+.1f'%v for v in a))
if __name__=='__main__':
    print('== 早盤（空手逐年 2015~2026）'); L=lambda l,**k:line(l,g2(**k),g2(mask=NOPOS,**k),2015)
    L('現行'); 
    for sl in (.35,.5,1.,1.5): L(f'停損{sl}',sl=sl)
    for tp in (.5,.75,1.,0.): L(f'停利{tp or "無"}',tp=tp)
    for be in (.25,.5,.75): L(f'賺{be}後保本',be=be)
    for tr in (.4,.6,.8): L(f'回落{tr}出場',tr=tr)
    for e,n in ((135,'11:00'),(195,'12:00'),(255,'13:00')): L(f'{n} 出場',end=e)
    for k,n in ((44,'9:30'),(59,'9:45'),(89,'10:15'),(104,'10:30'),(134,'11:00')): L(f'{n} 進場',k=k)
    for th in (.1,.15,.25,.3,.4): L(f'跳空門檻{th}',th=th)
    for m in (.05,.1,.2): L(f'10點離開盤>{m}',m=m)
    print('== 夜盤（空手逐年 2017~2026）'); L=lambda l,**k:line(l,n2(**k),n2(mask=NF,**k),2017)
    L('現行')
    for sl in (.35,.5,1.,1.5): L(f'停損{sl}',sl=sl)
    for tp in (.5,.75,1.,1.5): L(f'停利{tp}',tp=tp)
    for be in (.25,.5,.75): L(f'賺{be}後保本',be=be)
    for tr in (.4,.6,.8): L(f'回落{tr}出場',tr=tr)
    for e,n in ((60,'01:00'),(180,'03:00'),('usclose','美股收盤'),('night','04:59')): L(f'{n} 出場',ex=e)
    for mm in (15,20,45,60,90): L(f'開盤後{mm}分',mm=mm)
    for th in (.05,.1,.2,.25,.3): L(f'門檻{th}',th=th)
