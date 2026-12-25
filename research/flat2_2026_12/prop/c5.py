"""C5 美股開盤 90 分以後到收盤的走勢，隔天 08:45～09:15 會不會拉回？和其他時段組合：逐一把 (訊號時段, 持有時段) 都算成損益，全部日子、2017/5～2026/12，扣成本；再看季線下、空手。
每一格＝門檻 0.15 ATR、順勢或逆勢取相關的方向；這是把整張表攤開看，不是挑一格。"""
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/prop')
from lib import *
a=np.arange(ND); u=np.where(DST,390,450); cl=np.where(DST,779,839); ec=np.where(SETT,283,298)
# 時間點（價格、所在盤別欄）
PT={'13:45昨':PC,'15:00':nO[:,0],'16:00':nC[:,59],'17:30':nC[:,149],'美開':nO[a,u],'美開+30':nC[a,u+29],'美開+90':nC[a,u+89],'美收-60':nC[a,cl-60],'美收':nC[a,cl],'05:00':nC[:,-1],'08:45':day_o,'09:15':dC[:,29],'10:00':dC[:,74],'11:30':dC[:,164],'12:45':dC[:,239],'13:44':dC[a,ec]}
K=list(PT); P=np.column_stack([PT[k] for k in K]); ok=HASN&~SYN&np.isfinite(PA); BL=PC<MA60; PF=np.r_[False,FLAT[:-1]]&FLAT; PN=np.r_[False,NOPOS[:-1]]&NOPOS
rows=[]
for i in range(len(K)-2):
    for j in range(i+1,len(K)-1):
        x=(P[:,j]-P[:,i])/PA
        for h in range(j+1,len(K)):
            y=(P[:,h]-P[:,j])/PA; m=ok&np.isfinite(x)&np.isfinite(y)&(abs(x)>.15); s=np.sign(x); c=COST*P[:,j]/PA; z=s*y
            f=lambda q:(q.sum(),(z[q]).mean(),tstat(z[q])); A=f(m); B=f(m&BL); C=f(m&PF); D=f(m&PN); H1=f(m&(YR<=2021)); H2=f(m&(YR>=2022)); rows.append((K[i],K[j],K[h],*A,B[1],B[2],C[0],C[1],C[2],D[1],D[2],H1[2],H2[2],c[m].mean()))
d=pd.DataFrame(rows,columns='起 訊號點 出 n 全 t 下 t下 n空 空 t空 沒台指 t沒 t前 t後 成本'.split()); d.to_pickle(CA+'c5.pkl'); print(len(d),'組')
pd.set_option('display.width',220); pd.set_option('display.unicode.east_asian_width',True)
for lab,k in (('全部日子順勢最強','t'),('季線下','t下'),('沒台指部位','t沒'),('空手','t空')): print(lab,'順勢'); print(d.sort_values(k,ascending=False).head(14).round(3).to_string(index=False)); print(lab,'逆勢'); print(d.sort_values(k).head(10).round(3).to_string(index=False))
print('整張表 t 的分布：全部 平均%.2f 標準差%.2f；空手 平均%.2f 標準差%.2f'%(d.t.mean(),d.t.std(),d['t空'].mean(),d['t空'].std()))
