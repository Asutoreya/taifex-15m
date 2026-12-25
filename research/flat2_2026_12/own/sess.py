"""各狀態下，台指報酬拆成：夜盤（13:45→05:00，含 15:00 開盤）、清晨跳空（05:00→08:45）、日盤（08:45→13:45）。2017/5 夜盤開始後。每天用指數報酬（沒乘槓桿）。"""
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/w')
from px import *
sd=st.set_index('date'); t=json_=__import__('json'); TR=[]
for s_ in('old','new'):
    J=t.load(open(PK+f'trades_{s_}.json')); TR+=J['txL']
ent=set(x['entryDate'] for x in TR); a=np.arange(ND); pc=PC; n=np.log(NGT_C/pc); g=np.log(day_o/NGT_C); d=np.log(day_c/day_o); D=np.array(DATES)
hold=np.zeros(ND,bool)                       # 前一晚就抱著（進場日之前那晚沒有）
for x in TR:
    e,xx=x['entryDate'],x['exitDate'] or '9999'
    for i in range(ND):
        if e<DATES[i]<=xx: hold[i]=True
dayh=np.array([STATE[i]=='long' for i in range(ND)]); ok=HASN&np.isfinite(pc)&np.array([x>='2017-05-16' for x in DATES])
def f(x,m): y=x[m&ok&np.isfinite(x)]; return '%4d天 每天%+.3f%% 標準差%.2f%% t%5.2f 年化夏普%5.2f'%(len(y),y.mean()*100,y.std()*100,tstat(y),y.mean()/y.std()*245**.5)
for lab,mn,md in (('多單',hold,dayh),('抱0050',STATE=='0050',STATE=='0050'),('完全空手',FLAT,FLAT),('全部',np.ones(ND,bool),np.ones(ND,bool))):
    print(lab,'\n  夜盤',f(n,mn),'\n  清晨',f(g,mn),'\n  日盤',f(d,md)); 
    for y0,y1 in ((2017,2020),(2021,2023),(2024,2026)): m=(YR>=y0)&(YR<=y1); print('     ',y0,y1,'夜%+.3f 清晨%+.3f 日%+.3f'%tuple(100*np.nanmean(x[k&m&ok]) for x,k in ((n,mn),(g,mn),(d,md))))
