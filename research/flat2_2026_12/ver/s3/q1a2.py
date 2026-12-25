"""定義的小差別會不會改變結論：p1 用『22:00 前最後一筆』或『22:00 那分鐘開盤價』；結算日 C 用次月收盤／調整後近月／跳過。"""
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/ver/s3')
from q1a import *
for t in T: t['qo']=[(t['E'][EM.index(m)]-t['p0'])/t['A'] for m in QM]
def pk(cat,side,p1='q',settle='次月',fri=False,yr=None,sl=.75,qt=.15):
    o=[]; k=QM.index(30); j=EM.index(30); l=SL.index(sl)
    for t in T:
        if not t['us'] or (not fri and t['gap']!=1) or (cat and t['cat'] not in cat): continue
        q=t[p1][k]; g=t['G'] if settle=='次月' else t['Gadj']
        if settle=='跳過' and t['how']!='同合約': continue
        if not abs(q)>qt or (side and (not np.isfinite(g) or np.sign(g)*np.sign(q)!=side)): continue
        if yr and not yr(t['y']): continue
        o.append(t['R'][j,0 if q>0 else 1,l])
    return o
for p1,a in (('q','p1＝22:00 前最後一筆'),('qo','p1＝22:00 開盤價')):
    for se in('次月','調整','跳過'):
        x=pk(('0050',),1,p1,se); y=pk(('0050',),-1,p1,se); print(a,'結算日',se,'｜同向',st(x),'拿掉最好5筆',round(np.mean(np.sort(x)[:-5]),3),'前',round(np.mean(pk(("0050",),1,p1,se,yr=lambda v:v<=2021)),3),'後',round(np.mean(pk(("0050",),1,p1,se,yr=lambda v:v>=2022)),3),'｜反向',st(y))
print('含週五全部',st(pk(None,1,'qo','調整',True)),'｜',st(pk(None,-1,'qo','調整',True)))
print('空手',st(pk(('空手',),1,'qo','調整')),'｜',st(pk(('空手',),-1,'qo','調整')))
