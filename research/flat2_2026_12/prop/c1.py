"""C1 各時段報酬之間的相關（台指 2017/5～2026/12；日盤部分 2011 起）。列＝先發生的時段，欄＝後面的時段。單位 ATR。
時段：G＝昨日盤收→夜盤開 15:00；N1 15:00-16:00；N2 16:00-17:30；N3 17:30-21:30(美開前)；U0 美開後30分；U1 30-90分；U2 90分-美收前1h；U3 美股最後1h；NG 05:00→08:45；D1 08:45-09:15；D2 -10:00；D3 -11:30；D4 -12:45；D5 -13:44。"""
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/prop')
from lib import *
a=np.arange(ND); u=np.where(DST,390,450); cl=np.where(DST,779,839)   # 美股收盤（夏令 04:00、冬令 05:00）
P={'dc':PC,'n0':nO[:,0],'n60':nC[:,59],'n150':nC[:,149],'u0':nO[a,u],'u30':nC[a,u+29],'u90':nC[a,u+89],'uL':nC[a,cl-60],'uc':nC[a,cl],'n5':nC[:,-1],'o':day_o,'d30':dC[:,29],'d75':dC[:,74],'d165':dC[:,164],'d240':dC[:,239],'c':dC[a,np.where(SETT,283,298)]}
seg=[('G','dc','n0'),('N1','n0','n60'),('N2','n60','n150'),('N3','n150','u0'),('U0','u0','u30'),('U1','u30','u90'),('U2','u90','uL'),('U3','uL','uc'),('NG','n5','o'),('D1','o','d30'),('D2','d30','d75'),('D3','d75','d165'),('D4','d165','d240'),('D5','d240','c')]
X_=np.column_stack([(P[b]-P[c])/PA for _,c,b in seg]); nm=[s[0] for s in seg]; n8=HASN&~SYN
BL=PC<MA60
def tab(m,lab):
    Z=X_[m]; Z=np.where(np.abs(Z)>4,np.sign(Z)*4,Z); k=len(nm); C=np.full((k,k),np.nan); T=C.copy()
    for i in range(k):
        for j in range(i+1,k):
            q=np.isfinite(Z[:,i])&np.isfinite(Z[:,j]); 
            if q.sum()>50: r=np.corrcoef(Z[q,i],Z[q,j])[0,1]; C[i,j]=r; T[i,j]=r*np.sqrt(q.sum())
    print(lab,'天數',m.sum(),'；平均(ATR)',' '.join(f'{a}:{b:+.3f}' for a,b in zip(nm,np.nanmean(Z,axis=0)))); print(pd.DataFrame(T,index=nm,columns=nm).round(1).to_string(na_rep=''))
pd.set_option('display.width',200)
tab(n8,'全部有夜盤的日子：t 值'); tab(n8&BL,'季線下：t 值'); PF=np.r_[False,FLAT[:-1]]&FLAT; tab(n8&PF,'空手：t 值')
