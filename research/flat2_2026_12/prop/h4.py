"""H4 早盤修正：外國市場的出場時間、樣本外參數（用日經＋澳洲挑、套到台指）、和 gap10／night 的重疊、10:00 之後接 gap10。"""
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/prop')
from h3 import *
import h2 as H2, base_short as bs, io, contextlib
from c3 import on,twdn
print('== 外國：出場時間（扣 0.02% 成本）；起點＝紐約 11:00／12:00，門檻 .3/.4/.5 平均')
XX={}
for k,tz,op,cl_ in (('JP225_USD','Asia/Tokyo',900,1500),('AU200_AUD','Australia/Sydney',1000,1600)):
    df=H2.loc(k,tz,op,cl_,0); tw=(on(df.index,twdn).shift(1)==1).values; dn=(df.dn==1).values; XX[k]=df
    for m in (15,30,45,60,75,90,120,180,'c'):
        y=((df[f'm{m}' if m!='c' else 'c']-df.o)/df.atr).values; c=.0002*(df.o/df.atr).values; o_=[]
        for lab,M in (('全部',np.ones(len(df),bool)),('自己季線下',dn),('台股季線下',tw)):
            r=[]
            for st in ('us11','us12'):
                x=((df.us16-df[st])/df.atr).values
                for th in (.3,.4,.5): s=np.where(abs(x)>th,-np.sign(x),0); q=(s!=0)&np.isfinite(y)&np.isfinite(x)&M; z=(s*y-c)[q]; r.append((z.mean(),tstat(z),len(z)))
            o_.append(f'{lab} {np.mean([a[0] for a in r]):+.3f}(t{np.mean([a[1] for a in r]):.1f},n{np.mean([a[2] for a in r]):.0f})')
        print('  ',k,'出場 +',m,'分',' ｜ '.join(o_))
