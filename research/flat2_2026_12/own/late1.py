"""H1：日盤最後一段動能（昨收→t0 的漲跌，t0→13:44 順勢）；H2：夜盤美股最後一段。先看全部日子、分年代，再看沒有台指部位／空手。單位 ATR、已扣 0.025%。"""
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/w')
from px import *
ok=np.isfinite(PA)&~SYN&~SETT&np.isfinite(dC[:,298]); era=[('2011-16',YR<=2016),('2017-20',(YR>=2017)&(YR<=2020)),('2021-26',YR>=2021)]
def col(hhmm): h,m=map(int,hhmm.split(':')); return h*60+m-525        # 日盤：hh:mm 開盤那一分鐘的欄
print('日盤 t0→13:44，方向＝昨收(13:45)→t0')
rows=[]
for ref,rn in ((PC,'昨收'),(np.where(HASN,NGT_C,PC),'夜收'),(day_o,'今開')):
    for t0 in ('12:45','13:00','13:15','13:20','13:25','13:30'):
        j=col(t0); p=dO[:,j]; x=(p-ref)/PA; y=np.sign(x)*(dC[:,298]-p)/PA-COST*p/PA
        for th in (0,.3,.5,.75,1.,1.5):
            m=ok&np.isfinite(x)&(abs(x)>th); r=[rn,t0,th]
            for _,e in [('all',ok)]+era: z=y[m&e]; r+=[len(z),round(z.mean(),4),round(tstat(z),1)]
            for e in (NOPOS,FLAT): z=y[m&e]; r+=[len(z),round(z.mean(),4),round(tstat(z),1)]
            rows.append(r)
d=pd.DataFrame(rows,columns=['ref','t0','th']+[a+b for a in ('全','11-16','17-20','21-26','無台指','空手') for b in ('n','avg','t')]); pd.set_option('display.width',260); pd.set_option('display.max_rows',500); pd.set_option('display.unicode.east_asian_width',True)
print(d[d.th.isin([0,.5,1.,1.5])].to_string(index=False))
