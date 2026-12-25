"""A5 夜盤「跳空＋確認」放到期交所的道瓊／那斯達克／標普期貨與電子期（2017～2023/3）。gap 參考價：前一個美股收盤（夏令 04:00／冬令 05:00）→美股開盤，或日盤收盤 13:45→美股開盤。"""
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/prop')
from a3 import *
a=np.arange(ND); PF=np.r_[False,FLAT[:-1]]&FLAT; PN=np.r_[False,NOPOS[:-1]]&NOPOS; BL=~UPTX
def ngc(q,tg=.2,t0=0.,mm=30,sl=.75,cost=.0004,same=1,ref='day',exit_='open'):
    rf=q.PC0; A=q.PAp*rf
    if ref=='us':                                   # 前一個美股收盤：前一列（前一個交易日的夜盤）最後成交
        rr=np.r_[np.nan,q.NC[:-1]]; same_con=np.r_[False,q.con[1:]==q.con[:-1]]; rf=np.where(same_con,rr,np.nan)
    p0=q.nB[a,U].astype(float); j0=q.nJ[a,U]; p1=q.nC[a,U+mm].astype(float); g=(p0-rf)/A; x=(p1-p0)/A; s=np.where(abs(x)>t0,np.sign(x),0); s=np.where((abs(g)>tg)&(np.sign(g)==same*s)&(abs(g)<6),s,0) if same else s
    m=(s!=0)&np.isfinite(A)&q.HN&(j0>=0)&(j0<U+5); r=np.flatnonzero(m); e=(U+mm)[r]; R=walk2(q.nO,q.nH,q.nL,q.nC,np.nan_to_num(q.nV),r,e,np.full(len(r),839),s[r].astype(np.int64),sl*A[r],np.zeros(len(r))); pn=R[:,0].copy(); h=(R[:,1]==0)&np.isfinite(q.OP[r])
    if exit_=='open': pn[h]=(s[r]*(q.OP[r]-R[:,3]))[h]
    y=pn/A[r]-cost*R[:,3]/A[r]; ok=np.isfinite(y)&(R[:,4]-e<=15); return r[ok],s[r][ok],y[ok]
if __name__=='__main__':
    for k in ('TX','TE','UNF','UDF','SPF'):
        q=prod(k)
        for ref in ('day','us'):
            for ex in ('open','05'):
                o=[]
                for same in (1,-1):
                    r,s,y=ngc(q,cost=CN[k],same=same,ref=ref,exit_=ex); o.append(('同向 ' if same>0 else '反向 ')+' '.join(f'{n} %d %+.3f t%.1f'%(m[r].sum(),y[m[r]].mean() if m[r].sum() else 0,tstat(y[m[r]])) for n,m in (('全',np.ones(ND,bool)),('季線下',BL),('空手',PF),('沒台指',PN))))
                print(k,'參考',ref,'出',ex,'｜'.join(o))
