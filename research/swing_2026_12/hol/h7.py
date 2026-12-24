"""費半（USD）那條：買進日是週五／美股連假前、台股連假期間外資 z 不更新，會不會比較差。＋壓力測試：每次連假都假設滿倉做多／放空。"""
from h5 import *
import live_backtest as LB
def sox_trades():
    out=[]
    for seg in ('old','new'):
        R_,tx,st0=bt(seg); sx=[b for b in LB.SX if b['d']<=(O1 if seg=='old' else S1)]; Dx=[b['d'] for b in sx]; ix={d:i for i,d in enumerate(Dx)}; twd=set(b['d'] for b in LB.TX)
        for t in R_['soxL'][1]:
            i,j=ix[t['entryDate']],ix[t['exitDate']]; gn_=(DT(Dx[i+1])-DT(Dx[i])).days
            # 抱單期間台股連假：連續 ≥3 個平日沒開台股
            k=0;mx=0
            for q in range(i,j+1): k=0 if Dx[q] in twd else k+1; mx=max(mx,k)
            out.append(dict(d=t['entryDate'],wd=DT(t['entryDate']).weekday(),gn=gn_,R=t.get('wR',t.get('R')),stop='停損' in t['why'],why=t['why'],n=j-i,tw=mx,early=t['entryDate'] in EC))
    return out
def p(lab,T,m):
    v=np.array([t['R'] for t in T if m(t)],float)
    if len(v)==0: return print('  %-22s 0筆'%lab)
    print('  %-22s %3d筆 平均%+.2fR 中位%+.2f 勝率%3.0f%% 停損%3.0f%%'%(lab,len(v),v.mean(),np.median(v),100*(v>0).mean(),100*np.mean([t['stop'] for t in T if m(t)])))
if __name__=='__main__':
    T=sox_trades(); print('費半做多',len(T),'筆（2015/6～2026/12）'); p('全部',T,lambda t:True)
    for w in range(5): p('週'+'一二三四五'[w]+'買',T,lambda t:t['wd']==w)
    p('買完是一般週末',T,lambda t:t['gn']==3); p('買完是美股長週末(≥4天)',T,lambda t:t['gn']>=4); p('買完是美股平日休',T,lambda t:t['gn']==2); p('抱單期間台股連休≥3個平日',T,lambda t:t['tw']>=3); p('沒有',T,lambda t:t['tw']<3)
    # 費半日K：隔天數 vs 跳空
    sx=LB.SX; g=np.array([(DT(sx[i]['d'])-DT(sx[i-1]['d'])).days for i in range(1,len(sx))]); a=np.array([sx[i-1]['atr'] or np.nan for i in range(1,len(sx))],float); gap=np.array([sx[i]['o']-sx[i-1]['c'] for i in range(1,len(sx))])/a
    print('費半日K',sx[0]['d'],len(sx)); 
    for lab,m in (('隔天照開',g==1),('一般週末',g==3),('美股長週末≥4天',g>=4),('平日休一天',g==2)): v=gap[m&np.isfinite(gap)]; print('  %-14s %4d次 開盤跳空平均%+.3f 標準差%.2f 最差%+.2f'%(lab,len(v),v.mean(),v.std(),v.min()))
    # 壓力測試
    i=np.arange(21,len(D_)); atp=at[i-1]/c[i-1]; lv=np.minimum(2.5,.15/(2*atp)); gp=(o[i]/c[i-1]-1); g_=G[i]; yr=np.array([int(D_[k][:4]) for k in i])
    print('\n壓力測試：每次都假設多單滿倉（規則的倍數）跨過去，對帳戶的影響')
    for nm,m in (('隔天照開',g_==1),('一般週末',g_==3),('4～5 天',(g_>=4)&(g_<=5)),('≥6 天',g_>=6)):
        for y0 in (1998,2015): v=(lv*gp*100)[m&(yr>=y0)]; print('  %-8s %d年起 %4d次 平均%+.2f%% 最差%+.1f%% 最差5%%%+.1f%% 賠>5%%:%.1f%% 賠>10%%:%.1f%%｜放空時 最差%+.1f%%'%(nm,y0,len(v),v.mean(),v.min(),np.percentile(v,5),100*(v<-5).mean(),100*(v<-10).mean(),-v.max()*1.25))
    k=np.argsort(np.where(g_>=4,lv*gp,9))[:10]
    for q in k: print('   ',D_[i[q]-1],'→',D_[i[q]],g_[q],'天 開盤%+.2f%% 倍數%.2f → 帳戶%+.1f%%'%(gp[q]*100,lv[q],lv[q]*gp[q]*100))
