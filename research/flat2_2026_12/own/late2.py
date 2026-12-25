"""H2：夜盤美股最後一段（t0→05:00 或→隔天 08:45），方向＝美股開盤（或 15:00、昨收）→t0。先看全部晚上，再分年代、空手。單位 ATR，扣 0.025%。"""
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/w')
from sz0 import *
pd.set_option('display.width',260); pd.set_option('display.max_rows',500); pd.set_option('display.unicode.east_asian_width',True)
a=np.arange(ND); us=np.where(DST,390,450); close=us+390; rows=[]      # 美股開盤欄；收盤＝夏令 04:00、冬令 05:00
valid=HASN&np.isfinite(PA)&~SYN; PF=np.r_[False,FLAT[:-1]]
early=(YR<=2021); late=(YR>=2022)
def add(lab,ref,t0,end,th,nxt=False):
    j=np.minimum(t0,839); p=nO[a,j]; x=(p-ref)/PA; out=day_o if nxt else nC[a,np.minimum(end,839)]; y=np.sign(x)*(out-p)/PA-COST*p/PA; m=valid&np.isfinite(x)&np.isfinite(y)&(abs(x)>th); r=[lab,th]
    for e in (valid,early,late,NOPOS,NF): z=y[m&e]; r+=[len(z),round(z.mean(),4) if len(z) else np.nan,round(tstat(z),1) if len(z)>2 else np.nan]
    rows.append(r)
op=nO[a,us]
for mins in (120,90,60,30):
    for rn,ref in (('美股開盤',op),('昨收',PC),('夜盤開盤',nO[:,0])):
        for th in (0,.3,.6):
            add(f'收盤前{mins}分→美股收盤 方向={rn}',ref,close-mins,close-1,th)
            if mins==60: add(f'收盤前{mins}分→隔天08:45 方向={rn}',ref,close-mins,None,th,True)
for th in (0,.3,.6): add('美股收盤→隔天08:45 方向=美股開盤',op,close-1,None,th,True); add('05:00→08:45 方向=昨收',PC,np.full(ND,839),None,th,True)
print(pd.DataFrame(rows,columns=['單','門檻']+[q+b for q in ('全','17-21','22-26','無台指','空手夜') for b in ('n','avg','t')]).to_string(index=False))
