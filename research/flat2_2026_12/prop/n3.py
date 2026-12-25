"""N3 夜盤單改良（美股開盤 30 分順勢＋要和 13:45→美股開盤同向；擴大到抱 0050 的晚上）完整驗證。
先算好每個晚上、每個 (mm, 停損, 延遲) 的『做多』『做空』損益，再套訊號 → 整片參數、丟硬幣、平移、逐年往前走都很快。"""
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/prop')
from n2 import *
MM=(15,20,30,45,60,75,90); SL=(.5,.75,1.,9.); OK=HASN&np.isfinite(PA)&np.isfinite(PC)&np.isfinite(day_o)&~SYN&KN
o=nO[a,u]; G=(o-PC)/PA; Q={mm:(nO[a,u+mm]-o)/PA for mm in MM}
def both(mm,sl,delay=0,cost=COST,exit_='open'):
    """回傳 (做多損益, 做空損益)，單位 ATR，長度 ND；exit_ open＝隔天 08:45；ngt＝夜盤 04:59；數字＝隔天日盤第幾欄收盤（另帶停損只看夜盤）。"""
    out=[]
    r=np.flatnonzero(OK); e=(u+mm+delay)[r]
    for s in (1,-1):
        R=walk(nO,nH,nL,nC,r,e,np.full(len(r),839),np.full(len(r),s,np.int64),sl*PA[r],np.zeros(len(r))); en=nO[r,e]; p=R[:,0].copy(); h=R[:,1]==0
        if exit_=='open': p[h]=(s*(day_o[r]-en))[h]
        elif isinstance(exit_,int):   # 08:45 之後繼續抱到日盤某分鐘，日盤也有同一個停損
            i=np.flatnonzero(h); rr=r[i]; st=en[i]-s*sl*PA[rr]; q=np.empty(len(i))
            for n_,(x,s0) in enumerate(zip(rr,st)):
                end=min(exit_,LASTD[x]-1)
                if s*(dO[x,0]-s0)<=0: q[n_]=s*(dO[x,0]-en[i][n_]); continue
                lo=dL[x,:end+1] if s>0 else dH[x,:end+1]; hit=np.flatnonzero(s*(lo-s0)<=0); q[n_]=s*((s0 if len(hit) else dC[x,end])-en[i][n_])
            p[i]=q
        z=np.full(ND,np.nan); z[r]=p/PA[r]-cost*en/PA[r]; out.append(z)
    return out
def sig(tg,t0,mm,same=1):
    q=Q[mm]; s=np.where(abs(q)>t0,np.sign(q),0.)
    if same==1: s=np.where((abs(G)>tg)&(np.sign(G)==s),s,0)
    elif same==-1: s=np.where((abs(G)>tg)&(np.sign(G)==-s),s,0)
    return np.where(OK&np.isfinite(q)&np.isfinite(G),s,0)
def pnl(s,LS): return np.where(s>0,LS[0],np.where(s<0,LS[1],np.nan))
PF1=PF&NEXT1; P51=P5&NEXT1; PN1=PN&NEXT1
if __name__=='__main__':
    B={(mm,sl):both(mm,sl) for mm in MM for sl in SL}; Bn={mm:both(mm,.75,exit_='ngt') for mm in MM}
    TG=(0.,.1,.2,.3,.5); T0=(0.,.05,.1,.15,.2,.3)
    print('晚上數：空手隔天有開 %d、抱0050 隔天有開 %d、抱0050 全部 %d、沒台指全部 %d、全部 %d'%((PF1&OK).sum(),(P51&OK).sum(),(P5&OK).sum(),(PN&OK).sum(),OK.sum()))
    H=[]
    for sm in (1,0,-1):
        for tg in (TG if sm else (0.,)):
            for t0 in T0:
                for mm in MM:
                    for sl in SL:
                        x=pnl(sig(tg,t0,mm,sm),B[(mm,sl)]); H.append((sm,tg,t0,mm,sl,*[v for m in (PF1,P51,P5,PN1,PN,OK) for z in [x[m&np.isfinite(x)]] for v in (len(z),z.mean() if len(z) else np.nan,tstat(z) if len(z)>9 else np.nan)]))
    H=pd.DataFrame(H,columns=['same','tg','t0','mm','sl']+[f'{n}_{v}' for n in ('空手隔開','抱0050隔開','抱0050','沒台指隔開','沒台指','全部') for v in ('n','m','t')]); H.to_pickle(CA+'n3.pkl')
    for sm,lab in ((1,'同向'),(0,'不看方向（＝現行 night）'),(-1,'反向')):
        h=H[H.same==sm]; print(lab,len(h),'組：'); 
        for n in ('空手隔開','抱0050隔開','抱0050','沒台指隔開','沒台指','全部'): print('   ',n.ljust(7),'平均的中位 %+.3f，正的比例 %.0f%%，t 中位 %.2f，最差 %+.3f，筆數中位 %d'%(h[n+'_m'].median(),(h[n+'_m']>0).mean()*100,h[n+'_t'].median(),h[n+'_m'].min(),h[n+'_n'].median()))
    h=H[(H.same==1)&(H.sl==.75)]
    for n in ('沒台指','全部'):
        for tg in (0.,.2): print(f'同向 停損.75 gap>{tg} {n}：列＝開盤後門檻、欄＝分鐘'); print(h[h.tg==tg].pivot(index='t0',columns='mm',values=n+'_m').round(3).to_string()); print(h[h.tg==tg].pivot(index='t0',columns='mm',values=n+'_t').round(1).to_string())
    print('同向 沒台指 依 gap 門檻×分鐘（t0=.15）'); print(h[h.t0==.15].pivot(index='tg',columns='mm',values='沒台指_m').round(3).to_string()); print('停損'); print(H[(H.same==1)&(H.t0==.15)&(H.mm==30)].pivot(index='tg',columns='sl',values='沒台指_m').round(3).to_string())
