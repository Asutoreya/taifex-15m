"""I2 h12 掃出來的第二個：昨天 13:45 收盤 → 15:00 夜盤開盤 的跳動（那 75 分鐘台指期停市）→ 隔天 09:30→13:44 順勢（季線下 t4.6）。
理由（先寫）：這 75 分鐘日、港、中股還在交易；台灣法人要到隔天現貨開盤才能照這個消息調整，分批做 → 隔天日盤延續。真的的話：季線上也該有、越大越明顯、電子期也有、兩段年份都有、別的市場『收盤後 75 分』→ 隔天也該延續。"""
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/prop')
from h1 import *
import base_short as bs
KN=np.array([d>='2017-05-16' for d in DATES]); an=np.arange(ND); x=(nO[:,0]-PC)/PA; q=ok&KN&np.isfinite(x)
ST=(('全部',q),('17-21',q&(YR<=2021)),('22-26',q&(YR>=2022)),('季線下',q&~UP),('季線上',q&UP),('沒台指',q&NOPOS),('空手',q&FLAT),('抱0050',q&NOPOS&~FLAT),('有台指',q&~NOPOS))
def tr(sg,k,e=None):   # 欄 k 開盤進、ENDC 出；停損 0.75、成本
    r=np.flatnonzero((sg!=0)&q&np.isfinite(dO[:,k])); ee=ENDC[r] if e is None else np.minimum(np.full(len(r),e),ENDC[r]); R=walk(dO,dH,dL,dC,r,np.full(len(r),k),ee,sg[r].astype(np.int64),.75*PA[r],np.zeros(len(r))); z=np.full(ND,np.nan); z[r]=R[:,0]/PA[r]-COST*dO[r,k]/PA[r]; return z
if __name__=='__main__':
    print('13:45→15:00 跳動的標準差 %.3f ATR；|x|>.1 %d 天、>.2 %d、>.3 %d'%(np.std(x[q]),(abs(x[q])>.1).sum(),(abs(x[q])>.2).sum(),(abs(x[q])>.3).sum()))
    for k,lab in ((0,'08:45'),(15,'09:00'),(45,'09:30'),(75,'10:00')):
        for th in (0.,.05,.1,.15,.2,.3): z=tr(np.where(abs(x)>th,np.sign(x),0),k); print(lab,f'>{th}',' ｜ '.join(n+' '+f(z[m]) for n,m in ST))
    z=tr(np.where(abs(x)>.1,np.sign(x),0),45); print('逐年 >.1 09:30：全部',' '.join(f'{y}:{np.nansum(z[YR==y]):+.1f}({np.isfinite(z[YR==y]).sum()})' for y in range(2017,2027)),'｜季線下',' '.join(f'{y}:{np.nansum(z[(YR==y)&~UP]):+.1f}({np.isfinite(z[(YR==y)&~UP]).sum()})' for y in range(2017,2027)))
    rg,sg,xg,_=bs.gap10(mask=ok); g=np.zeros(ND); g[rg]=sg; s=np.where(abs(x)>.1,np.sign(x),0)
    for n,m in ST: print(n,'和 gap10 同向的日子',f(z[m&(g==s)&(s!=0)]),'反向',f(z[m&(g==-s)&(s!=0)]),'沒有 gap10',f(z[m&(g==0)&(s!=0)]))
    TE=prod('TE'); xt=(TE.nB[:,0]/TE.PC0-1)/TE.PAp; 
    for th in (.05,.1,.2): s=np.where((abs(xt)>th)&TE.HN,np.sign(xt),0); y=np.where(s!=0,s*(TE.dC[an,ENDC]/TE.dC[:,44]-1)/TE.PAp-.0004/TE.PAp,np.nan); print('電子期 >',th,' ｜ '.join(n+' '+f(y[m]) for n,m in ST))
