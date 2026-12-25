"""H6 日、澳的同一個迴歸：早盤走勢 ＝ 前段(當地收盤→紐約 11:00) ＋ 後段(11:00→16:00) ＋ 跳空(16:00→當地開盤)；看『前段延續、後段修正』是不是普遍。"""
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/prop')
from h1 import *
import h2 as H2, statsmodels.api as sm
from c3 import on,twdn
w=lambda x:np.clip(x,-1.5,1.5)
for k,tz,op,cl_ in (('JP225_USD','Asia/Tokyo',900,1500),('AU200_AUD','Australia/Sydney',1000,1600)):
    df=H2.loc(k,tz,op,cl_,0); tw=(on(df.index,twdn).shift(1)==1).values; dn=(df.dn==1).values; old=np.asarray(df.index<'2017-05-16')
    pc=df.c.shift(1); 
    for en in ('m60','m120','c'):
        for lab,M in (('全部',np.ones(len(df),bool)),('自己季線下',dn),('台股季線下',tw),('季線上（台股）',~tw),('2017/5 以前台股季線下',tw&old)):
            y=((df[en]-df.o)/df.atr).values; X_=np.column_stack([((df.us11-pc)/df.atr).values,((df.us16-df.us11)/df.atr).values,((df.o-df.us16)/df.atr).values]); q=M&np.isfinite(y)&np.isfinite(X_).all(1)&(abs(X_)<5).all(1); r=sm.OLS(w(y[q]),sm.add_constant(w(X_[q]))).fit(cov_type='HC1'); print(k,en.ljust(4),lab,'n',q.sum(),'前段 %.3f(t%.1f) 後段 %.3f(t%.1f) 跳空 %.3f(t%.1f)'%(r.params[1],r.tvalues[1],r.params[2],r.tvalues[2],r.params[3],r.tvalues[3]))
