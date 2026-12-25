"""規格 V 的樣本：用我第一段自己寫的引擎（ver/s1/shorts.py）重建 gap10／night 每一筆，加上『進場前就知道的波動』和『線上會不會做』。
輸出 s2/base.pkl：list of dict(kind,d,v,r,rS,ok,flat,all,…)。r、rS＝0.75、0.5 ATR 停損版的損益（ATR 單位，已扣來回 0.025%）。"""
import sys,json,pickle,numpy as np
sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/ver/s1')
from shorts import *
ix={d:i for i,d in enumerate(dates)}
TR={k:[] for k in('txL','txS','runs')}
for f in('old','new'):
    j=json.load(open(S+f'w/pack/trades_{f}.json'))
    for k in TR: TR[k]+=j[k]
def overnight(ev,d):
    """ev 收盤後到 d 開盤這段夜盤，手上有沒有台指部位；d 早上 08:45 有沒有要進場。停損在日盤成交（ev 當天停損＝晚上已經空手）。"""
    for k,L in TR.items():
        for t in L:
            x=t['exitDate'] or '9999'; stop='停損' in (t['why'] or '')
            if t['entryDate']<=ev and (x>ev): return '夜裡有部位'
            if t['entryDate']==d: return '明早進場'
    return ''
def build():
    out=[]
    for t in gap():
        p=prevT[ix[t['d']]]; q=st.get(t['d'])
        out.append(dict(kind='g',d=t['d'],y=int(t['d'][:4]),v=atr[p]/dc[p],A=t['A'],e=t['e'],s=t['s'],r=t['r'],rS=t['rS'],how=t['how'],howS=t['howS'],st=t['state'],sett=t['sett'],
                        ok=bool(q) and t['busy']==0,flat=bool(q) and t['busy']==0 and t['state']=='flat',vd=dates[p]))
    for t in night():
        p=ix[t['d']]; q=st.get(t['nd']); why=overnight(t['d'],t['nd']) if q else '沒有狀態'
        w0=bool(q) and q['state']=='0050'
        out.append(dict(kind='n',d=t['d'],nd=t['nd'],y=int(t['d'][:4]),v=atr[p]/dc[p],A=t['A'],e=t['e'],s=t['s'],r=t['r'],rS=t['rS'],how=t['how'],howS=t['howS'],st=q['state'] if q else '',sett=t['sett'],
                        ok=bool(q) and not why and not w0,flat=bool(q) and not why and not w0,why=why or ('明天抱 0050' if w0 else ''),vd=dates[p],f=t['f']))
    return out
if __name__=='__main__':
    B=build(); pickle.dump(B,open(S+'ver/s2/base.pkl','wb'))
    for k,nm in(('g','gap10 沒有台指部位'),('n','night 線上會做')):
        L=[t for t in B if t['kind']==k and t['ok'] and t['d']>='2015-06-15']; show([t['r'] for t in L],nm+' 0.75'); show([t['rS'] for t in L],nm+' 0.5'); print('   期間',L[0]['d'],L[-1]['d'],'波動≥1.5%',sum(t['v']>=.015 for t in L),'波動中位',round(np.median([t['v'] for t in L])*100,2),'%')
    old=[t for t in pickle.load(open(S+'ver/tmp/shorts.pkl','rb'))[1] if t['d']>='2015-06-15' and t['st1']=='flat' and t['b1']==0]; new={t['d'] for t in B if t['kind']=='n' and t['ok']}
    print('第一段的 106 筆裡，這次排除的：',[(t['d'],next(x['why'] for x in B if x['kind']=='n' and x['d']==t['d'])) for t in old if t['d'] not in new])
    print('ATR 檢查 最後一天',dates[-1],round(atr[-1],1),'線上 1416.2；收盤',dc[-1])
