"""整數口、正2 零頭、小帳戶 1.5 倍、行情差 0.8 對帳戶的影響（今天的指數級距：微台一口值多少錢照 2026/12 的 38,306 換算）。"""
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/ver/s1')
from acct import *
def go(seg,small,cut8):
    if seg=='new': R_,tx,_=rules(start=S0,end=S1,small=small,cut8=cut8); return R_,tx,S0
    R_,tx,_=rules(start=O0,end=O1,ZT=ZTL,ZO={},D1=DAYL,small=small,cut8=cut8); return R_,tx,O0
for seg,m0 in (('new',10*38306/10700),('old',10*38306/9500)):
    print('\n==',seg)
    for small in(False,True):
        R_,tx,st0=go(seg,small,True); nm='1.5 倍' if small else '標準'
        pr(f'{nm} 理想部位',A2(R_,tx,st0)); 
        for cap in (4e5,1e6,3e6): pr(f'{nm} 本金 {cap/1e4:.0f} 萬、整數口＋正2 零頭',A2(R_,tx,st0,cap=cap,mult=m0))
        pr(f'{nm} 本金 40 萬、整數口、不買正2',A2(R_,tx,st0,cap=4e5,mult=m0,etf2=False))
        R8,tx8,_=go(seg,small,False); pr(f'{nm} 理想部位、沒有行情差 0.8',A2(R8,tx8,st0)); print('   行情差期間',(R_['v8'] or {}).get('spans'))
