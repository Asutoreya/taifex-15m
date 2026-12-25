"""夜盤單的訊號起點：從哪裡開始量？{13:45, 15:00, 17:30, 美開} → 美開+{15,30,45,60}；門檻 .1～.3；出場 05:00／08:45／09:15／10:00。每個起點看 80 組的中位數。停損 0.75 ATR（夜盤用 walk，隔天早上用隔夜價差＋日盤最高最低近似）。"""
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/w')
from sz0 import *
a=np.arange(ND); u=np.where(DST,390,450); K17=np.array([d>='2017-05-16' for d in DATES]); ok=HASN&~SYN&np.isfinite(PA)&K17; ST={'13:45':PC,'15:00':nO[:,0],'17:30':nO[:,150],'美開':nO[a,u]}
EV=pd.read_csv(PK+'free.csv').set_index('date'); NN=np.zeros(ND,bool)            # 隔天日曆日有開、美股有開（全部狀態）
for d,r in EV.iterrows():
    if d in DIX and r.nextcal and r.usopen: NN[DIX[d]]=True
SV=np.r_[False,(STATE[:-1]=='0050')]&(STATE=='0050')
def one(start,m,th,ex,mask,sl=.75,both=False):
    e=u+m; mv=(nO[a,e]-ST[start])/PA; q=ok&mask&(abs(mv)>th)&np.isfinite(mv)&np.isfinite(day_o)
    if both: z=(nO[a,e]-nO[a,u]); q&=np.sign(z)==np.sign(mv)
    r=np.flatnonzero(q); s=np.sign(mv[r]).astype(np.int64); R=walk(nO,nH,nL,nC,r,e[r],np.full(len(r),839),s,sl*PA[r],np.zeros(len(r))); ent=nO[r,e[r]]; hit=R[:,1]==1; x=R[:,0].copy()
    if ex!='05:00':
        st_=ent-s*sl*PA[r]; o=day_o[r]; g=~hit; y=s*(o-ent); 
        if ex!='08:45':
            k={'09:15':29,'10:00':74}[ex]; W=walk(dO,dH,dL,dC,r,np.zeros(len(r),int),np.full(len(r),k),s,np.maximum(s*(o-st_),1e-9),np.zeros(len(r))); z=np.where(s*(o-st_)<=0,0.,W[:,0]); y=y+z
        x=np.where(hit,x,y)
    return r,s,x/PA[r]-COST*ent/PA[r]
f=lambda x:'%4d筆 勝%4.1f%% %+.3f t%4.1f'%(len(x),100*(x>0).mean(),x.mean(),tstat(x)) if len(x)>4 else '%d筆'%len(x)
MK={'全部晚上':NN,'季線下':NN&BELOW,'空手（線上條件）':NF,'抱0050':NN&SV,'季線上':NN&~BELOW}
if __name__=='__main__':
    for lab,mk in MK.items():
        print('==',lab)
        for s0 in ST:
            for both in ((False,True) if s0!='美開' else (False,)):
                T=[(tstat(x),x.mean(),len(x),x.sum()) for m in (15,30,45,60) for th in (.1,.15,.2,.25,.3) for ex in ('05:00','08:45','09:15','10:00') for r,s,x in [one(s0,m,th,ex,mk,both=both)] if len(x)>9]; T=np.array(T); q=one(s0,30,.15,'08:45',mk,both=both)[2]; q2=one(s0,30,.3,'08:45',mk,both=both)[2]
                print('  起點 %-6s%s 80組 正%3.0f%% 平均中位%+.3f t中位%.2f 合計中位%+.1f ｜+30分 .15 08:45 %s｜門檻.3 %s'%(s0,'＋美開後同向' if both else '            ',100*(T[:,1]>0).mean(),np.median(T[:,1]),np.median(T[:,0]),np.median(T[:,3]),f(q),f(q2)))
