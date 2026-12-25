"""H3 早盤修正單（夜盤後段大走勢 → 08:45 逆勢 → 09:45～10:00 出）完整驗證：整片參數、丟硬幣、平移、往前走、成本、停損、逐年、電子期、美股期。"""
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/prop')
from h1 import *
KS=(30,60,90,120,150,180); TH=(.25,.3,.35,.4,.45,.5,.6); EX=(29,44,59,74,89,104,134); LATE={k:(nC[:,-1]-nC[a,u+k-1])/PA for k in KS}
BASE={e:np.where(ok,(dC[np.arange(ND),np.minimum(e,ENDC)]-day_o)/PA,np.nan) for e in EX}; CST=COST*day_o/PA     # 做多的毛利（ATR）；無停損
KN=np.array([d>='2017-05-16' for d in DATES]); ST=(('全部',ok&KN),('季線下',~UP&KN&ok),('沒台指',NOPOS&KN&ok),('空手',FLAT&KN&ok),('抱0050',NOPOS&~FLAT&KN&ok))
GR=[(k,th,e) for k in KS for th in TH for e in EX]; SG=np.array([np.where(np.isfinite(LATE[k])&(abs(LATE[k])>th),-np.sign(LATE[k]),0) for k,th,e in GR]); YY=np.array([BASE[e] for k,th,e in GR])
def tm(S_,mask,Y=YY,c=CST):
    x=np.where(S_!=0,S_*Y-c,np.nan)[:,mask]; n=np.isfinite(x).sum(1); m=np.nansum(x,1)/np.maximum(n,1); v=np.sqrt(np.nansum((x-m[:,None])**2,1)/np.maximum(n-1,1)); return np.where(n>=15,m/v*np.sqrt(n),0),m,n
if __name__=='__main__':
    RG=np.random.default_rng(3); print(len(GR),'組（起點×門檻×出場）')
    for lab,mk in ST:
        t,m,n=tm(SG,mk); i=t.argmax(); obs=(t.max(),np.median(t),np.median(m)); z=[]
        for _ in range(1000): e=RG.integers(0,2,ND)*2-1; tt,mm,_n=tm(SG*e,mk); z.append((tt.max(),np.median(tt),np.median(mm)))
        ix=np.flatnonzero(mk); y=[]
        for s in range(5,len(ix)-5,max(1,len(ix)//500)): S2=np.zeros_like(SG); S2[:,ix]=np.roll(SG[:,ix],s,axis=1); tt,mm,_n=tm(S2,mk); y.append((tt.max(),np.median(tt),np.median(mm)))
        z=np.array(z); y=np.array(y); p=lambda q:tuple(round(float((q[:,j]>=obs[j]).mean()),4) for j in range(3))
        print(f'{lab}：平均的中位 {obs[2]:+.3f}、正的比例 {(m>0).mean()*100:.0f}%、t 中位 {obs[1]:.2f}、最好 t {obs[0]:.2f} {GR[i]} n{n[i]} {m[i]:+.3f}｜校正 p 丟硬幣（最好 t、中位 t、中位平均）{p(z)} 平移 {p(y)}')
    H=pd.DataFrame(GR,columns=['k','th','e']); 
    for lab,mk in ST[:4]: t,m,n=tm(SG,mk); H['m']=m; H['t']=t; print(lab,'平均（列＝起點 美開後分、欄＝門檻；三種出場 09:15/09:45/10:00/10:30 平均）'); print(H[H.e.isin([44,59,74,104])].pivot_table(index='k',columns='th',values='m').round(3).to_string())
    print('\n逐年（起點 90、門檻 .4、10:00 出）合計 ATR(筆)／（起點60～120、門檻.3～.5 27 組平均，每筆）')
    g=[i for i,x in enumerate(GR) if x[0] in (60,90,120) and x[1] in (.3,.4,.5) and x[2] in (59,74,104)]; X_=np.where(SG!=0,SG*YY-CST,np.nan); i0=GR.index((90,.4,74))
    for lab,mk in ST: print('  ',lab,' '.join(f'{y}:{np.nansum(X_[i0][mk&(YR==y)]):+.1f}({np.isfinite(X_[i0][mk&(YR==y)]).sum()})' for y in range(2017,2027))); print('        27 組平均',' '.join(f'{y}:{np.nanmean(X_[g][:,mk&(YR==y)]):+.3f}' for y in range(2017,2027)))
    print('\n往前走（用過去全部日子挑 起點×門檻×出場；2019 起）')
    A=X_; 
    for src,sm in (('全部日子挑',ok&KN),('沒台指日挑',NOPOS&ok&KN)):
        got=np.full(ND,np.nan); pk=[]
        for y in range(2019,2027):
            p=A[:,sm&(YR<y)]; n=np.isfinite(p).sum(1); t=np.where(n>=25,np.nanmean(p,1)/np.nanstd(p,1)*np.sqrt(n),-9); i=t.argmax(); got[YR==y]=A[i][YR==y]; pk.append(f'{y}:{GR[i]}')
        print('  ',src,' ｜ '.join(n+' '+f(got[m]) for n,m in ST),pk)
    print('\n停損、成本（起點 90、門檻 .4、10:00）'); x=LATE[90]
    for sl in (.3,.5,.75,1.,9.): print('  停損',sl,' ｜ '.join(n+' '+f(fade(x,.4,74,sl=sl)[m]) for n,m in ST))
    print('  成本×2',' ｜ '.join(n+' '+f(fade(x,.4,74,cost=.0005)[m]) for n,m in ST)); print('  拿掉最好5筆',' ｜ '.join(n+' %+.3f'%best5(fade(x,.4,74)[m]) for n,m in ST)); print('  隔夜跨週末（週一）',f(fade(x,.4,74)[ok&KN&np.array([(pd.Timestamp(DATES[i])-pd.Timestamp(PREVD[i])).days>1 for i in range(ND)])]))
    print('\n電子期（2017/5～2023/3）')
    TE=prod('TE'); an=np.arange(ND); lt=(TE.nC[:,-1]-TE.nC[an,u+89])/TE.PC0/TE.PAp; 
    for th in (.3,.4,.5):
        for e in (59,74):
            s=np.where((abs(lt)>th)&TE.HN,-np.sign(lt),0); z=np.where(s!=0,s*(TE.dC[:,e]/TE.OP-1)/TE.PAp-.0004/TE.PAp,np.nan); print(f'  >{th} 欄{e}',' ｜ '.join(n+' '+f(z[m]) for n,m in ST))
    print('美股期（UDF／UNF 自己的後段走勢，08:45 進）')
    for k,c in (('UDF',.0003),('UNF',.0004)):
        q=prod(k); lt=(q.nC[:,-1]-q.nC[an,u+89])/q.PC0/q.PAp
        for th in (.3,.5):
            s=np.where((abs(lt)>th)&q.HN,-np.sign(lt),0); z=np.where(s!=0,s*(q.dC[:,74]/q.OP-1)/q.PAp-c/q.PAp,np.nan); print('  ',k,f'>{th} 10:00',' ｜ '.join(n+' '+f(z[m]) for n,m in ST))
