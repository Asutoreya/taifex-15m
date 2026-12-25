"""規格 V 的口數與統計（自己寫）。本金固定、指數固定、每筆當天的 ATR%，不複利。"""
import pickle,csv,numpy as np
S='/tmp/claude-0/s/639170154110/scratchpad/'
B=pickle.load(open(S+'ver/s2/base.pkl','rb')); DAYS=[r['date'] for r in csv.DictReader(open(S+'w/pack/state.csv'))]; DI={d:i for i,d in enumerate(DAYS)}
YRS=(np.datetime64(DAYS[-1])-np.datetime64(DAYS[0])).astype(int)/365.25
G=[t for t in B if t['kind']=='g' and t['ok'] and t['d']>='2015-06-15']; N=[t for t in B if t['kind']=='n' and t['ok'] and t['d']>='2015-06-15']; ALL=sorted(G+N,key=lambda t:(t['d'],t['kind']))
# 夜盤單的損益記在隔天（平倉那天）
def di(t): return DI[t['d']] if t['kind']=='g' else DI[t['nd']]
IDX=np.array([di(t) for t in ALL]); V=np.array([t['v'] for t in ALL]); R=np.array([t['r'] for t in ALL]); RS=np.array([t['rS'] for t in ALL]); KG=np.array([t['kind']=='g' for t in ALL]); Y=np.array([t['y'] for t in ALL])
def lots(cap,X,v,px=38300.,intq=True):
    """回傳 (口數, 停損倍數)。X 可以是陣列。"""
    X=np.broadcast_to(X,v.shape); A=v*px
    if not intq: return cap*X/(.75*A*10),np.full(v.shape,.75)
    q=np.floor(cap*X/(.75*A*10)+1e-9); q2=np.floor(cap*X/(.5*A*10)+1e-9); return np.where(q>0,q,q2),np.where(q>0,.75,.5)
def pnl(cap,X,px=38300.,intq=True,v=None,r=None,rs=None):
    v=V if v is None else v; r=R if r is None else r; rs=RS if rs is None else rs
    q,k=lots(cap,X,v,px,intq); return q*10*np.where(k==.75,r,rs)*v*px/cap, q*10*k*v*px/cap, q       # 損益、停損一次賠多少（都是本金比例）
def stat(p,idx=None,days=None,yrs=None):
    idx=IDX if idx is None else idx; d=np.zeros(len(DAYS)); np.add.at(d,idx,p); c=np.r_[0,np.cumsum(d)]; dd=(c-np.maximum.accumulate(c)).min()
    s=d.std(); return p.sum()/(yrs or YRS)*100,dd*100,d.mean()/s*252**.5 if s else 0.
def X2(v,th=.015,hi=.03,lo=.015): return np.where(v>=th,hi,lo)
if __name__=='__main__':
    print('樣本',len(G),'＋',len(N),f'筆，{YRS:.2f} 年；波動≥1.5% 的筆數 gap10 {(V[KG]>=.015).sum()}、night {(V[~KG]>=.015).sum()}')
    for cap in(4e5,6e5,1e6,2e6,1e7):
        a=pnl(cap,.02); b=pnl(cap,X2(V)); f=lambda x:f'一年 {stat(x[0])[0]:+5.1f}% 回落 {stat(x[0])[1]:6.1f}% 夏普 {stat(x[0])[2]:.2f}｜做 {int((x[2]>0).sum())} 筆、停損一次平均賠 {x[1][x[2]>0].mean()*100:.2f}%'
        print(f'{cap/1e4:5.0f} 萬 現行 2%：{f(a)}\n         新規則 ：{f(b)}')
