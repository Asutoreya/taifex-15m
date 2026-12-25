"""FIN4 兩份規格的逐筆清單（重做的人拿來對帳）：prop/trades_night50.csv、prop/trades_fade.csv。單位 ATR（昨收 ATR20）；價格是往回調整換月後的。"""
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/prop')
from fin import *
an=np.arange(ND); B=N.both(30,.75); s=N.sig(0.,.15,30,1); x=N.pnl(s,B); r=np.flatnonzero(E50&np.isfinite(x)); R=walk(nO,nH,nL,nC,r,(u+30)[r],np.full(len(r),839),s[r].astype(np.int64),.75*PA[r],np.zeros(len(r)))
A=pd.DataFrame(dict(晚上=[PREVD[i] for i in r],隔天=[DATES[i] for i in r],美開=['21:30' if DST[i] else '22:30' for i in r],收盤1345=PC[r].round(1),美開價=nO[r,u[r]].round(1),加30分價=nO[r,u[r]+30].round(1),ATR20=PA[r].round(1),G=N.G[r].round(3),Q=N.Q[30][r].round(3),方向=s[r].astype(int),停損=R[:,1].astype(int),隔天0845=day_o[r].round(1),淨損益ATR=x[r].round(4))); A.to_csv(S+'prop/trades_night50.csv',index=False)
L=(nC[:,-1]-nC[an,u+89])/PA; z=fade(L,.4,74,sl=.75); q=np.flatnonzero(FLAT&KN&np.isfinite(z)); sd_=-np.sign(L[q]).astype(np.int64); W=walk(dO,dH,dL,dC,q,np.zeros(len(q),np.int64),np.full(len(q),74),sd_,.75*PA[q],np.zeros(len(q)))
F_=pd.DataFrame(dict(交易日=[DATES[i] for i in q],加90分=['23:00' if DST[i] else '00:00' for i in q],加90分價=nC[q,u[q]+89].round(1),收0500=nC[q,-1].round(1),ATR20=PA[q].round(1),L=L[q].round(3),方向=sd_,開0845=day_o[q].round(1),價1000=dC[q,74].round(1),停損=W[:,1].astype(int),淨損益ATR=z[q].round(4))); F_.to_csv(S+'prop/trades_fade.csv',index=False)
print(len(A),A.淨損益ATR.mean().round(4),A.停損.sum(),'｜',len(F_),F_.淨損益ATR.mean().round(4),F_.停損.sum()); print(A.tail(9).to_string(index=False)); print(F_.tail(9).to_string(index=False))
