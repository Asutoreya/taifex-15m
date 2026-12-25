"""I1 每一段夜盤都拆成『跟美股』和『台指自己的』，看下一段是延續還是修正。段：13:45→美開、美開→+30、+30→+90、+90→05:00、05:00→08:45；後面的報酬看到 08:45、10:00、13:44。"""
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/prop')
from h8 import *
TX={'pc':PC,'o':nO[a,u],'m30':nC[a,u+29],'m90':nC[a,u+89],'e5':nC[:,-1],'e845':day_o,'e10':dC[:,74],'c':dC[an,ENDC]}
w=lambda x:np.clip(x,-3,3)
def seg(k,s,e): 
    tx=(TX[e]/TX[s]-1)*100; tx=np.where(ok,tx,np.nan); us=(UA[k][e]/UA[k][s]-1).values*100; b=rollb(tx,us); return b*us,tx-b*us,b
SG_=[('pc','o'),('pc','m30'),('o','m30'),('m30','m90'),('m90','e5'),('e5','e845'),('pc','e5'),('pc','e845')]; FW=[('o','m30'),('o','m90'),('m30','m90'),('m30','e5'),('m30','e845'),('m90','e5'),('e845','e10'),('e845','c')]; ORD=['pc','o','m30','m90','e5','e845','e10','c']
for (s,e) in SG_:
    for (s2,e2) in FW:
        if ORD.index(s2)<ORD.index(e): continue
        if e=='e845' and s2!='e845': continue
        o_=[]
        for k in ('UDF','UNF','NAS','NQ'):
            if (s in ('o',) or e in ('o',)) and k=='NQ': continue
            fit,res,b=seg(k,s,e); y=(TX[e2]/TX[s2]-1)*100
            for lab,M in (('全',ok),('下',~UP),('沒',NOPOS)):
                q=M&KN&np.isfinite(res)&np.isfinite(y)
                if q.sum()<60: continue
                r=sm.OLS(w(y[q]),sm.add_constant(np.column_stack([w(fit[q]),w(res[q])]))).fit(cov_type='HC1'); o_.append(f'{k}{lab} 美{r.params[1]:+.2f}(t{r.tvalues[1]:.1f}) 自{r.params[2]:+.2f}(t{r.tvalues[2]:.1f})')
        print(f'{s}→{e} 對 {s2}→{e2}：',' ｜ '.join(o_))
