"""真的發生過的大跳空（1998 起 ≤ −5%）：那時規則手上有沒有單；如果剛好抱著（用當時 ATR 算的槓桿）帳戶會賠多少。"""
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/ver/s1')
from acct import *
import csv as _c
stt={r['date']:r for r in _c.DictReader(open(S_+'w/pack/state.csv'))}
print('日期        跳空   前一晚 ATR%  標準槓桿→帳戶   1.5倍槓桿→帳戶   那天規則狀態（前一天收盤）  外資 z')
n=0
for i in range(1,len(TX)):
    b,p=TX[i],TX[i-1]; g=b['o']/p['c']-1; r=ROLL.get(b['d'],0)/p['c']; g-=r
    if abs(g)>=.045 and b['d']>='2008' and p['atr']:
        l=swing.lev_cap(p['c'],p['atr'],swing.LEV,swing.RISK); l2=min(3.75,swing.lev_cap(p['c'],p['atr'],swing.LEV*1.5,swing.RISK*1.5))
        print(f"{b['d']}  {g*100:+5.1f}%   {p['atr']/p['c']*100:4.1f}%      {l:.2f} → {l*g*100:+5.0f}%     {l2:.2f} → {l2*g*100:+5.0f}%     {stt.get(p['d'],{}).get('state','－'):6s} busy {stt.get(b['d'],{}).get('busy','－')}   {ZT.get(p['d'],ZTL.get(p['d']))}")
