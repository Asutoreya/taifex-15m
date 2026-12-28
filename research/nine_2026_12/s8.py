"""使用者要的版本：原本的跳空單（08:45 離夜盤收盤 >θ、10:00 沒被拉回 08:45 開盤）＋「09:00 開盤也跳空 >θ、10:00 沒被拉回 09:00 開盤」，兩個有一個成立就做。
09:00 用期貨（對 05:00 收盤）、加權第一筆（對昨收）、加權 09:01（對昨收）三種；同一段期間比合起來有沒有變好。最後一種是回測引擎不變、只多進場日。"""
from base9 import *
P10=px(600); I10=IC('10:00'); u=ap*IP; D=np.array(DATES); hv=np.isfinite(IO)
mdd=lambda x:(np.cumsum(x)-np.maximum.accumulate(np.r_[0,np.cumsum(x)])[1:]).min()
def line(nm,s,m,**k):
    d,_,x,_=go(np.where(np.isfinite(s),s,0),mask=m,**k); print('   %-20s'%nm,one(d,x),'總和 %+6.1f 最大回落 %5.1f ATR'%(x.sum(),mdd(x))); return d,x
SRC={'期貨 09:00':lambda t:gapc(P900,REF,P10,t),'加權第一筆':lambda t:gapc(IO,IP,I10,t,u),'加權 09:01':lambda t:gapc(I1,IP,I10,t,u)}
if __name__=='__main__':
    a0=gapc(P845,REF,P10,.2)
    for nm,f in SRC.items():
        b=f(.2); per=[('2015/6～2026/12 空手日',NOPOS)] if nm=='期貨 09:00' else [('2019/1～2026/12 空手日',NOPOS&(D>='2019-01-24'))]
        if nm=='期貨 09:00': per.append(('2011～2026 全部日子',ok))
        else: per.append(('2019～2026 全部日子',ok&(D>='2019-01-24')))
        print('\n【%s】'%nm)
        for pn,m in per:
            c=np.where(a0!=0,a0,np.where(np.isfinite(b),b,0)); print(' ',pn,'｜兩個條件方向相反的日子',int((ok&m&(a0!=0)&(b==-a0)).sum())); line('原本',a0,m); line('只看多出來的',np.where(a0==0,b,0),m); line('兩個有一個就做',c,m); line('兩個都要成立',np.where(b==a0,a0,0),m)
            line('原本，成本加倍',a0,m,cost=2*COST); line('多出來的，成本加倍',np.where(a0==0,b,0),m,cost=2*COST)
        print('  09:00 門檻換一換（原本固定 0.2），空手日多出來的：',end=''); 
        for t in (.1,.15,.2,.25,.3,.4,.5): d,_,x,_=go(np.where((a0==0)&np.isfinite(f(t)),f(t),0),mask=per[0][1]); print(' >%.2f %d筆 %+.3f'%(t,len(x),x.mean()),end='｜')
        d,_,x,_=go(np.where((a0==0)&np.isfinite(b),b,0),mask=per[0][1]); print('\n  多出來的分年',' '.join('%d %+.1f(%d)'%(y,x[YR[d]==y].sum(),(YR[d]==y).sum()) for y in np.unique(YR[d])),'｜拿掉最好 5 筆 %+.3f'%np.sort(x)[:-5].mean())
        r=np.random.default_rng(1); bs=np.array([r.choice(x,len(x)).mean() for _ in range(10000)]); print('  多出來的平均的 90%% 範圍 %+.3f～%+.3f，真的 ≤0 的機率 %.0f%%'%(*np.quantile(bs,[.05,.95]),100*np.mean(bs<=0)))
