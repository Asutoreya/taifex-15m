"""期交所每日逐筆（Daily_YYYY_MM_DD.zip）→ TX 各月契約 1 分K。時間標在該分鐘的結束（和永豐 1m 相同：08:46 = 08:45:00～08:45:59）。"""
import re, sys, os, zipfile, glob, numpy as np
from multiprocessing import Pool
W=os.environ.get('TECHW',os.path.join(os.path.dirname(os.path.abspath(__file__)),'_cache'))+'/'; os.makedirs(W+'m1',exist_ok=True)
SRC=os.environ['TICKS']+'/data'; OUT=W+'m1'
RX=re.compile(rb'(\d{8}),TX +,(\d{6}) *,(\d{6,8}),([\d.]+),(\d+),')
def one(p):
    d=os.path.basename(p)[6:16].replace('_','-'); o=f'{OUT}/{d}.npy'
    if os.path.exists(o): return d,'有'
    try:
        z=zipfile.ZipFile(p); b=b''.join(z.read(i) for i in z.infolist() if i.filename.lower().endswith(('.rpt','.csv','.txt')))
    except Exception as e: return d,'壞檔 '+repr(e)[:60]
    m=RX.findall(b)
    if not m: return d,'沒有TX'
    D=np.array([int(x[0]) for x in m]); C=np.array([int(x[1]) for x in m]); T=np.array([int(x[2][:6]) for x in m]); P=np.array([float(x[3]) for x in m]); V=np.array([int(x[4]) for x in m])//2
    ok=P>0; D,C,T,P,V=D[ok],C[ok],T[ok],P[ok],V[ok]
    hh,mm=T//10000,T//100%100; mins=hh*60+mm
    td=int(d.replace('-',''))
    night=(mins>=14*60+30)|(mins<6*60)                       # 夜盤 15:00～05:00（算在下一個交易日）
    key=np.where(night,np.where(mins>=870,mins-1440,mins),mins)   # 夜盤 15:00→−540 … 04:59→299；日盤 08:45→525
    rows=[]
    for c in np.unique(C)[:3]:
        k=np.flatnonzero(C==c); kk=key[k]
        if len(k)==0: continue
        s=np.argsort(kk,kind='stable'); k=k[s]; kk=kk[s]       # 檔內同一契約本來就照時間排；穩定排序保留同分鐘內順序
        cut=np.flatnonzero(np.diff(kk))+1; a=np.r_[0,cut]; e=np.r_[cut,len(k)]
        p=P[k]; v=V[k]
        rows.append(np.c_[np.full(len(a),c),kk[a]+1,p[a],np.maximum.reduceat(p,a),np.minimum.reduceat(p,a),p[e-1],np.add.reduceat(v,a)])
    np.save(o,np.vstack(rows).astype(np.float64)); return d,'ok'
if __name__=='__main__':
    fs=sorted(glob.glob(SRC+'/Daily_*.zip')); r=[]
    with Pool(2) as pl:
        for i,x in enumerate(pl.imap_unordered(one,fs,chunksize=8)):
            r.append(x)
            if i%500==499: print(i+1,flush=True)
    bad=[x for x in r if x[1] not in('ok','有')]; print(len(r),'壞',bad[:20])
