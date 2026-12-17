"""跨市場檢驗：同樣的停損規則，固定口數 vs 持倉中補回進場槓桿。進場用和外資無關的趨勢訊號。"""
import eng; from eng import *
import glob, collections
def load(p):
    r=list(csv_rows(p)); return r
import csv
def csv_rows(p):
    for x in csv.DictReader(open(p)):
        k='time' if 'time' in x else 'date'
        try: o,h,l,c=(float(x[q]) for q in('open','high','low','close'))
        except: continue
        if min(o,h,l,c)<=0: continue
        yield x[k],o,max(o,h,l,c),min(o,h,l,c),c
def tx_old():
    day=collections.defaultdict(dict)
    for r in csv.DictReader(open(data.W+'fm_txd/fm_tx_daily.csv')):
        if r['futures_id']!='TX' or r['trading_session']!='position' or '/' in r['contract_date'] or 'W' in r['contract_date']: continue
        if float(r['volume'])>0: day[r['date']][r['contract_date']]=tuple(float(r[k]) for k in('open','max','min','close','volume'))
    out=[]
    for d in sorted(day):
        if d>='2018-08-01': break
        k=max(day[d],key=lambda k:day[d][k][4]); v=day[d][k]; out.append((d,)+v[:4])
    return out
F={'台指 1998–2018/7':tx_old()}
Y=data.W+'yahoo_us/'
for nm,f in(('標普500','y_us_spx'),('費半','y_us_sox'),('那斯達克','y_us_ixic'),('日經','y_as_n225'),('韓股','y_as_ks11'),('恆生','y_as_hsi'),('上證','y_as_sse'),('黃金','y_cm_gold'),('原油','y_cm_oil'),('銅','y_cm_copper'),('EEM','y_us_eem'),('EWT','y_us_ewt'),('TLT','y_us_tlt')):
    F[nm]=list(csv_rows(Y+f+'.csv'))
def prep(rows):
    O,H,L,C=[np.array([r[k] for r in rows]) for k in(1,2,3,4)]; m=len(C); A=np.full(m,np.nan)
    tr=np.maximum(H[1:],C[:-1])-np.minimum(L[1:],C[:-1]); tr=np.concatenate([[0],tr]); cs=np.cumsum(tr); A[20:]=(cs[20:]-cs[:-20])/20
    c=np.cumsum(np.concatenate([[0],C])); ma=lambda k:np.concatenate([np.full(k-1,np.nan),(c[k:]-c[:-k])/k])
    return O,H,L,C,A,ma
def gen(rows,kind,**kw):
    O,H,L,C,A,ma=prep(rows); m=len(C); ENT=np.zeros(m,bool); EXT=np.zeros(m,bool); z=np.zeros(m,bool)
    if kind=='站上60日線':
        x=C>ma(60); ENT[1:]=x[:-1]; EXT[1:]=~x[:-1]
    elif kind=='20日新高':
        hh=np.array([C[max(0,i-20):i].max() if i>20 else np.inf for i in range(m)]); x=C>hh; ENT[1:]=x[:-1]
    elif kind=='每10天無條件進場':
        ENT[::10]=True
    sc=100/C[0]; p=dict(P0); p.update(cap=1e9,frac=1.,fracc=0.,cost=0.,costp=.0002,sm=0.,sw=0.,top=0.,mult=1.); p.update(kw)
    tr=np.zeros((20000,5)); 
    zf=np.zeros(m)
    v,q,nt,turn=sim(O,H,L,C,A,zf,zf+np.nan,zf+np.nan,zf,zf+1,z,ENT,EXT,zf+1,z,z,61,m,np.array([float(p[k]) for k in KEYS]),tr)
    return v,nt,turn
if __name__=='__main__':
    tot=collections.defaultdict(list)
    for kind in('站上60日線','20日新高','每10天無條件進場'):
        print('==',kind)
        for nm,rows in F.items():
            s=f'{nm:14s}{rows[61][0][:4]}起 '
            a,nt,tb=gen(rows,kind); sa=st(a); s+=f"筆{nt:4d} 現行 年化{sa['cagr']:6.1f}% Sh{sa['sh']:5.2f} 回檔{sa['dd']:6.1f}% |"
            for b in(.05,.1,.2):
                v,_,tb2=gen(rows,kind,mode=1,band=b,addR=0); x=st(v); s+=f" 補槓桿{b}: {x['cagr']-sa['cagr']:+5.2f}% Sh{x['sh']-sa['sh']:+.3f} DD{x['dd']-sa['dd']:+5.1f} |"; tot[kind,b].append((x['cagr']-sa['cagr'],x['sh']-sa['sh'],x['dd']-sa['dd'],sa['cagr']))
            print(s)
    for k,x in tot.items():
        x=np.array(x); print(k,'年化變好的市場',(x[:,0]>0).sum(),'/',len(x),'平均年化差',x[:,0].mean().round(2),'Sharpe差',x[:,1].mean().round(3),'回檔差',x[:,2].mean().round(2),'| 現行有賺的市場中變好',((x[:,0]>0)&(x[:,3]>5)).sum(),'/',(x[:,3]>5).sum())
