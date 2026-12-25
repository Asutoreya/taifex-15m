"""兩招合計的停用線（用帳戶 %）：早盤＋夜盤合在一起算，從高點掉幾 % 就停。40 萬（現在波動、1 口、0.5 ATR 停損）與『不受整數口影響』（停損一次 2%）。"""
import sys,io,contextlib; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/w')
with contextlib.redirect_stdout(io.StringIO()): from kill1 import *
g75,n75=[np.asarray(f(mask=m,sl=.75)[2],float) for f,m in ((gap10,NOPOS),(night,NF))]; g50,n50=[np.asarray(f(mask=m,sl=.5)[2],float) for f,m in ((gap10,NOPOS),(night,NF))]
ng,nn=len(g75)/11.5,len(n75)/9.6; print('每年筆數 早盤 %.0f 夜盤 %.0f'%(ng,nn)); w=int(round(1000*nn/ng)); rng=np.random.default_rng(0)
def mix(a,b,h):   # 依每年筆數的比例混成一個抽樣池
    a=a-h*a.mean(); b=b-h*b.mean(); return np.r_[rng.choice(a,20000),rng.choice(b,int(20000*nn/ng))]
for nm,a,b,u in (('停損一次 2%（不受整數口影響）',g75,n75,2/.75),('40 萬、現在波動、1 口、0.5 ATR 停損',g50,n50,3.54)):
    print(nm)
    for lab,h in (('優勢照回測',0.),('優勢剩一半',.5),('沒有優勢',1.)):
        y=mix(a,b,h)*u; o=[]
        for line in (8.,10.,12.,15.,20.):
            z=[]
            for Y in (1,2,5): k=kill(y,20000,int(round((ng+nn)*Y)),line,True,11); z.append('%.0f'%((k[:,0]>0).mean()*100))
            o.append('−%g%%：%s'%(line,'/'.join(z)))
        print('   ',lab,'1/2/5 年內碰到的機率%  ','  '.join(o))
