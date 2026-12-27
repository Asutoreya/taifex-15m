"""共用：接上研究分支的回測框架，加上「離另一邊幾天」的標記和「某些單加大」的帳戶算法。
RS＝研究分支的工作目錄（預設 /tmp/rs）、OLDF＝2015～2018 外資期貨舊資料（準備方式見 README）。截止日固定 2026-12-24。"""
import os, sys, copy, inspect, bisect
RS=os.environ.get('RS','/tmp/rs'); os.environ.setdefault('OLDF','/home/user/joshua6300018/taifex_crawler/history_data')
_h=os.path.join(RS,'research','swing_2026_12','health')
if not os.path.isdir(_h): sys.exit(f'找不到研究分支：{_h}（看 README「怎麼跑」）')
sys.path.insert(0,_h)
from common import *
import live_backtest as LB
END_='2026-12-24'; TXP=[b for b in TX if b['d']<=END_]; ZP={d:z for d,z in ZTL.items() if d<=END_}; ZOP={d:z for d,z in ZO.items() if d<=END_}; OLDP={d:r for d,r in OLD.items() if d<=END_}
FAST=5      # 主要定義：5 個交易日內
# account2＝live_backtest.account，只多一個「這筆放空用幾倍」（sh['mk']）
_s=inspect.getsource(LB.account); _n=_s.replace('def account(','def account2(').replace('*post_k,mx_)',"*post_k*sh.get('mk',1.),mx_)"); assert _n.count("sh.get('mk',1.)")==1
exec(compile(_n,'account2','exec'),LB.__dict__); account2=LB.account2
def run(seg,z=None,o=None):
    """new＝2018/8～2026/12、old＝2015/6～2018/8（只有外資期貨）。"""
    if seg=='new': R_,tx,_=rules(start=S0,end=END_,ZT=ZT if z is None else z,ZO=ZO if o is None else o); return R_,tx,S0
    R_,tx,_=rules(start=O0,end=O1,ZT=ZTL if z is None else z,ZO={},D1=DAYL); return R_,tx,O0
def tags(R_,tx,Z):
    """gl：多單進場日 → 訊號日離上次 z ≤ −1.5 幾天；hp：放空進場日 → 前一筆多單抱幾天；gp：放空進場日 → 訊號日離上次 z ≥ +1.5 幾天。"""
    ds=[b['d'] for b in tx]; ix={d:i for i,d in enumerate(ds)}
    def back(i,s):
        for g in range(1,400):
            if i-g<0: return 999
            z=Z.get(ds[i-g])
            if z is not None and z*s<=-1.5: return g
        return 999
    gl={t['entryDate']:back(ix[t['entryDate']]-1,1) for t in R_['txL'][1]+([R_['txL'][0]] if R_['txL'][0] else [])}
    lx={t['exitDate']:t for t in R_['txL'][1]}
    return gl,{r['entryDate']:ix[r['entryDate']]-ix[lx[r['entryDate']]['entryDate']] for r in R_['runs']},{r['entryDate']:back(ix[r['entryDate']]-1,-1) for r in R_['runs']}
def A(R_,tx,st0,kl=None,kp=None):
    """理想部位的帳戶；kl(進場日)＝那筆多單的倍數、kp(進場日)＝那筆放空的倍數。"""
    Q=dict(R_); L=copy.deepcopy(R_['txL']); P=copy.deepcopy(R_['runs'])
    if kl:
        for t in L[1]+([L[0]] if L[0] else []): t['lev']*=kl(t['entryDate'])
    if kp:
        for r in P: r['mk']=kp(r['entryDate'])
    Q['txL']=L; Q['runs']=P; return account2(Q,tx,cap=4e9,mult=10.,start=st0)
def s4(v): s=st(v); return np.array([s['cagr'],s['sh'],s['dd']])          # 年化、夏普、最大回檔
ppct=lambda R_:{r['entryDate']:(r['entry']-r['exit'])/r['entry']*100 for r in R_['runs'] if r['exitDate']}
lR=lambda R_:{t['entryDate']:t['R'] for t in R_['txL'][1]}
