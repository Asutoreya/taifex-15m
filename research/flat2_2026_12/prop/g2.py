"""G2 把四個指數的散戶（NQ、ES、道瓊、羅素）z 平均成一個 → 台股季線下／空手時買台指，抱 5～20 天。2006～2015/6 沒看過；其他市場在自己季線下。"""
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/prop')
import io,contextlib
with contextlib.redirect_stdout(io.StringIO()): from g1 import *
Z=pd.DataFrame({k:zk(C[k]) for k in ('NQ','ES','道瓊','羅素')}); Z=Z.dropna(thresh=3); c4=Z.mean(axis=1); nqc=zk(C['NQ合併'])
def st_(x): return '%3d次 %+.2f%% 勝%.0f%% t%.1f'%(len(x),x.mean(),(x>0).mean()*100,tstat(x)) if len(x)>2 else '%d次'%len(x)
def ev2(z,px,h,th,a,b,cond=None,lo=-99):
    o=[];bs=[];ix=px.index
    for t,v in z.dropna().items():
        if not(a<=t<b): continue
        j=ix.searchsorted(t+pd.Timedelta(days=3),side='right')
        if j+h>=len(ix) or (cond is not None and not cond(ix[j])): continue
        r=(px.iloc[j+h]/px.iloc[j]-1)*100; bs.append(r); 
        if lo<v<=th: o.append(r)
    return np.array(o),np.array(bs)
def below(px,n=60): m=(px<px.rolling(n).mean()).shift(1); return lambda d:bool(m.get(d,False))
T=pd.Timestamp
for tgt in ('加權','日經','韓國','標普','那斯達克','費半'):
    px=PX[tgt]; bl=below(px)
    for lab,a,b,cd in (('2006/12～2015/6 自己季線下',T('2006-12-01'),T('2015-06-15'),bl),('2015/6～ 自己季線下',T('2015-06-15'),T('2027-01-01'),bl))+((('2015/6～ 空手',T('2015-06-15'),T('2027-01-01'),lambda d:bool(fl.get(d,False))),) if tgt in('加權','那斯達克','費半') else ()):
        for nm,z,ths in (('四指數平均',c4,(-.5,-.75,-1.,-1.25)),('NQ',Z.NQ,(-1.,-1.5))):
            o=[]
            for th in ths:
                for h in (5,10,20): x,bs=ev2(z,px,h,th,a,b,cd); o.append(f'≤{th} {h}日 {st_(x)}(平常{bs.mean():+.2f})')
            print(tgt,lab,nm,' ｜ '.join(o))
