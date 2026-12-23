"""讀資料：全部只用 repo 內的檔案（第一次會把研究壓縮檔解開到 _cache/）。"""
import csv, sys, os, bisect
import numpy as np
HERE=os.path.dirname(os.path.abspath(__file__)); os.chdir(HERE)
R=os.path.dirname(os.path.dirname(HERE))+'/'; W=os.path.join(HERE,'_cache')+'/'   # W：data/research/world 的壓縮檔解開到這裡
def _unpack(g):
    import tarfile
    d=W+g
    if not os.path.isdir(d):
        os.makedirs(d); tarfile.open(R+f'data/research/world/{g}.tar.gz').extractall(d,filter='data')
for _g in ('fm_txd','yahoo_us','fm_spot','treasury','cboe'): _unpack(_g)
sys.path.insert(0,R); sys.path.insert(0,R+'tools')
import foreign, opt_foreign, usmkt, signals, swing
def rd(p,key='time'):
    out={}
    for r in csv.DictReader(open(p,encoding='utf-8')):
        out[r[key]]=[float(r[k]) for k in('open','high','low','close')]
    return out
def tx_rows():
    t=rd(R+'data/hist/tx_1d.csv'); t.update(rd(R+'data/tx_1d.csv')); return t
def zfull(rows):
    """和 foreign.compute 一樣（含四捨五入到 2 位）"""
    ds=sorted(rows); nv=[rows[d]['net'] for d in ds]; Z={}
    for i in range(5,len(ds)):
        ch=[nv[k]-nv[k-5] for k in range(max(5,i-60),i)]
        if len(ch)<40: continue
        m=sum(ch)/len(ch); sd=(sum((x-m)**2 for x in ch)/len(ch))**.5
        if sd: Z[ds[i]]=round((nv[i]-nv[i-5])/sd,2)
    return Z
ZT=zfull(foreign.load(R+'data/foreign.csv'))
ZO=zfull(opt_foreign.load(R+'data/opt_foreign.csv'))
ZU=signals.retail_z(signals.weekly_cftc(signals.load_cftc(R+'data/cftc_nq.csv') if len(signals.load_cftc(R+'data/cftc_nq.csv'))>300 else signals.seed_cftc(R+'data'),signals.load_seen(R+'data/cftc_nq.csv')))
SPX=rd(W+'yahoo_us/y_us_spx.csv','date') if 'time' not in open(W+'yahoo_us/y_us_spx.csv').readline() else rd(W+'yahoo_us/y_us_spx.csv')
SPX.update(rd(R+'data/spx_1d.csv'))
SOX=rd(R+'data/hist/sox_1d.csv'); SOX.update(rd(R+'data/sox_1d.csv'))
VIX={}   # VIX 收盤（CBOE 全部歷史＋repo 的 data/vix_1d.csv）：美股濾網的 VIX 加大用
for _r in csv.DictReader(open(W+'cboe/cboe_VIX.csv')):
    _m,_d,_y=_r['DATE'].split('/'); _c=float(_r['CLOSE']); VIX[f'{_y}-{_m}-{_d}']=[_c,_c,_c,_c]
VIX.update(rd(R+'data/vix_1d.csv'))
def etf_yahoo(sym='0050'):
    out={}
    for r in csv.DictReader(open(R+f'data/research/{sym}_1d.csv')):
        c=float(r['close']); a=float(r['adjclose']); k=a/c if c else 1
        out[r['date']]=[float(r['open'])*k,float(r['high'])*k,float(r['low'])*k,a]
    if sym=='0050':
        rows={r['date']:(float(r['close']),float(r['adjclose'])) for r in csv.DictReader(open(R+'data/etf_0050.csv'))}
        last=max(out)
        if last in rows:
            k=out[last][3]/rows[last][1]
            for d,(c,a) in rows.items():
                if d>last: out[d]=[None,None,None,a*k]
    return out
