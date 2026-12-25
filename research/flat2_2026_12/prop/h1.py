"""H1 夜盤後段（美股開盤 90 分以後～05:00）大走勢 → 隔天 08:45 逆勢做到早盤。
理由：後半夜台灣的法人不在、量很薄，美股後段的大波動容易讓台指期過頭；早上台灣的人回來會修正。真的的話：①越薄的時段越明顯 ②越大越明顯 ③電子期也有 ④日經（美股後段大走勢 → 東京早盤）也該有 ⑤兩段年份都有。
訊號 05:00 就知道，08:45 開盤就能下單（不用盯盤）。"""
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/prop')
from lib import *
a=np.arange(ND); u=np.where(DST,390,450); cl=np.where(DST,779,839); ok=HASN&~SYN&np.isfinite(PA); UP=PC>MA60; ENDC=np.where(SETT,283,298)
f=lambda z:(lambda z:'%4d %+.3f t%4.1f'%(len(z),z.mean(),tstat(z)) if len(z)>2 else '%d'%len(z))(z[np.isfinite(z)])
def fade(x,th,e,sl=9.,ent=0,cost=COST,mask=None,thx=99.):
    s=np.where((abs(x)>th)&(abs(x)<=thx),-np.sign(x),0); m=ok&np.isfinite(x)&(s!=0)
    if mask is not None: m&=mask
    r=np.flatnonzero(m); ee=np.minimum(np.full(len(r),e),ENDC[r]); R=walk(dO,dH,dL,dC,r,np.full(len(r),ent),ee,s[r].astype(np.int64),sl*PA[r],np.zeros(len(r))); z=np.full(ND,np.nan); z[r]=R[:,0]/PA[r]-cost*dO[r,ent]/PA[r]; return z
if __name__=='__main__':
    ST=(('全部',ok),('17-21',YR<=2021),('22-26',YR>=2022),('季線下',~UP),('季線上',UP),('沒台指',NOPOS),('空手',FLAT))
    print('起點（美開後幾分鐘）× 門檻；08:45 開盤進、10:00 出、無停損')
    for k in (0,30,60,90,120,180,240):
        x=(nC[:,-1]-(nC[a,u+k-1] if k else nO[a,u]))/PA
        for th in (.3,.4,.5,.7): print(f'美開+{k} → 05:00 >{th}',' ｜ '.join(n+' '+f(fade(x,th,74)[m]) for n,m in ST))
    x=(nC[:,-1]-nC[a,u+89])/PA
    print('出場時間（>0.4）'); 
    for e in (14,29,44,59,74,104,134,164,224,298): print('  欄',e,' ｜ '.join(n+' '+f(fade(x,.4,e)[m]) for n,m in ST))
    print('進場延後（>0.4 → 10:00）')
    for d in (0,1,2,3,5,10,15,30): print('  +',d,' ｜ '.join(n+' '+f(fade(x,.4,74,ent=d)[m]) for n,m in ST))
    print('做多（前晚後段跌）／做空（前晚後段漲）'); z=fade(x,.4,74); print('  多',' ｜ '.join(n+' '+f(z[m&(x<0)]) for n,m in ST)); print('  空',' ｜ '.join(n+' '+f(z[m&(x>0)]) for n,m in ST))
    print('逐年',' '.join(f'{y}:{np.nansum(z[YR==y]):+.1f}({np.isfinite(z[YR==y]).sum()})' for y in range(2017,2027)))
    g=(day_o-nC[:,-1])/PA; print('05:00→08:45 又往回／繼續：往回',f(z[np.sign(g)==-np.sign(x)]),'繼續',f(z[np.sign(g)==np.sign(x)]),'幾乎沒動',f(z[abs(g)<.05]))
    print('從 05:00 就進（夜盤最後一分鐘賣掉，抱到 10:00）',f(np.where((abs(x)>.4)&ok,-np.sign(x)*(dC[:,74]-nC[:,-1])/PA-COST*day_o/PA,np.nan)))
