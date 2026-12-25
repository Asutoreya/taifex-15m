"""抱 0050 的日子：一半換成那斯達克／標普、或放大，假訊號世界（2000～2026，0050 用台指代替）與真實（2015/6～）都看。"""
from ovfake import *
AL,COST=pickle.load(open('align2.pkl','rb')); 
def idx_ret(k,scale):   # 全額持有某指數（1 倍名目 × 權重）
    return AL[k][0]
# 每個世界：etf 報酬＝eq − eq_no50（近似 sleeve 的日報酬），sleeve 權重未知 → 用同一權重換成美股：權重＝min(1,1%/(ATR%))
tx=pd.read_pickle('tx.pkl'); c=np.cumprod(1+tx.r.fillna(0)); pc=c.shift(1); hi=c*(tx.h/tx.c); lo=c*(tx.l/tx.c); atrp=(np.maximum(hi,pc)-np.minimum(lo,pc)).rolling(20).mean()/c; w1=np.minimum(1.,.01/atrp).shift(1)
def us_on_tw(k,D):
    R=AL[k][0]; j=D.searchsorted(IX,side='right'); o=np.zeros(len(D)+1); np.add.at(o,np.minimum(j,len(D)),np.where(IX>=D[0],R,0)); return o[:-1]
def line(nm,Dl): a=np.median(np.array(Dl),0); print('%-34s 年化%+5.2f 夏普%+.3f 回檔%+5.2f｜夏普變好 %.0f%% 回檔變淺 %.0f%%'%(nm,*a,(np.array(Dl)[:,1]>0).mean()*100,(np.array(Dl)[:,2]>0).mean()*100))
w_f=w1.reindex(ds).fillna(1).values; usr={k:us_on_tw(k,ds) for k in('IXIC','SPX','SOX','GLDx')}
print('假訊號世界 50 個')
V={'0050 放大 1.5 倍':lambda e,m:.5*e,'0050 放大 2 倍':lambda e,m:1.*e}
for k,l in(('IXIC','那斯達克'),('SPX','標普')):
    V[f'一半換{l}']=lambda e,m,k=k:-.5*e+.5*w_f*usr[k]*m; V[f'全部換{l}']=lambda e,m,k=k:-e+w_f*usr[k]*m; V[f'0050 之外再加 0.5 倍{l}']=lambda e,m,k=k:.5*w_f*usr[k]*m; V[f'0050 之外再加 1 倍{l}']=lambda e,m,k=k:1.*w_f*usr[k]*m
V['0050 之外再加 0.5 倍黃金']=lambda e,m:.5*usr['GLDx']*m
for nm,f in V.items():
    Dl=[]
    for i,x in enumerate(F_[:50]): e=x[1].astype(float)-x[2]; m=(x[3]==1); Dl.append(np.array(S(x[1]+f(e,m)))-np.array(S(x[1].astype(float))))
    line(nm,Dl)
base=pd.read_pickle('base_acct.pkl')
for seg in('old','new'):
    r=base[seg]; e=(r-base[seg+'_no50']).values; D=r.index; m=(s.st.reindex(D)=='0050').values; w_=w1.reindex(D).fillna(1).values; uu={k:us_on_tw(k,D) for k in('IXIC','SPX','SOX','GLDx')}; b=np.array(S(r.values)); print(seg,'真實 底 年化%.1f 夏普%.2f 回檔%.1f｜0050 日數 %d'%(*b,m.sum()))
    G={'放大1.5':.5*e,'放大2':1.*e}
    for k,l in(('IXIC','那'),('SPX','標')): G[f'一半換{l}']=-.5*e+.5*w_*uu[k]*m; G[f'全部換{l}']=-e+w_*uu[k]*m; G[f'再加0.5倍{l}']=.5*w_*uu[k]*m; G[f'再加1倍{l}']=w_*uu[k]*m
    for nm,a in G.items(): q=np.array(S(r.values+a))-b; print('   %-12s 年化%+.1f 夏普%+.2f 回檔%+.1f'%(nm,*q))
