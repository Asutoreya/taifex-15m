"""B：60 分K KD 突破單重算（舊引擎＋新資料）。分：全部、沒有台指部位、完全空手、抱 0050、有台指部位；逐年。"""
import warnings; warnings.filterwarnings("ignore"); import pandas as pd
import os,sys; os.environ['TECHW']='/tmp/claude-0/s/639170154110/scratchpad/w/tech'; os.environ['ATRN']='20'
FT='/tmp/claude-0/s/639170154110/scratchpad/rb/research/swing_2026_12/flat_tech'; sys.path.insert(0,FT)
from v2 import *
ST0=np.array([s if s is not None else '' for s in STATE])
def stt_of(R):
    i=R[:,0].astype(int); d=DAY[i]; q=np.where(SES[i]==1,d,np.maximum(d-1,0)); s=ST0[q]; return np.where((SES[i]==1)&INTR[d],'busy',s)
def ds(x): e=np.cumsum(x); return '%4d筆 勝%4.1f%% %+.3f t%4.1f 回落%5.1f'%(len(x),100*(x>0).mean(),x.mean(),t_(x),(e-np.maximum.accumulate(np.r_[0,e])[1:]).min()) if len(x)>4 else '%d筆'%len(x)
if __name__=='__main__':
    for lab,kw in (('B ATR≤2%',dict(use='B')),('B 不限波動',dict(use='B',bcap=99)),('A+B',dict(use='AB'))):
        R=sysv(False,**kw); x=xr(R); s=stt_of(R); y=YR[DAY[R[:,0].astype(int)]]; print(lab,'全部',ds(x),'｜完全空手',ds(x[s=='flat']),'｜抱0050',ds(x[s=='0050']),'｜有台指',ds(x[np.isin(s,['long','post','short','busy'])]))
        print('   四段',[ds(x[(y>=a)&(y<=b)]) for a,b in BL])
        R=sysv(True,**kw); x=xr(R); s=stt_of(R); y=YR[DAY[R[:,0].astype(int)]]; print('   線上會做的（沒有台指部位，規則進場就出）',ds(x),'｜完全空手',ds(x[s=='flat']),'｜抱0050',ds(x[s=='0050'])); print('   逐年 無部位',{int(k):(len(v),round(v.sum(),1)) for k,v in pd.Series(x).groupby(y)},'\n   逐年 完全空手',{int(k):(len(v),round(v.sum(),1)) for k,v in pd.Series(x[s=='flat']).groupby(y[s=='flat'])})
