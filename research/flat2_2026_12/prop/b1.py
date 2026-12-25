"""B1 gap10 的集成版：門檻 × 確認時間 各做一份再平均；和單一 (0.2, 10:00) 比。日序列（每天 ATR 損益，沒單＝0），用每日夏普比較；逐年。"""
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/w'); sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/prop')
from lib import *
import base_short as BS, itertools
TH=(.1,.15,.2,.25,.3,.4); KT={'09:05':19,'09:15':29,'09:30':44,'10:00':74,'10:30':104,'11:00':134}
ok=BS.ok; F0=FLAT; N0_=NOPOS; Y=YR
ser={}
for th,(kn,k) in itertools.product(TH,KT.items()):
    for sl,tp in ((.75,1.5),(.5,1.5),(1.,1.5),(.75,0.)):
        r,s,x,R=BS.gap10(th=th,k=k,sl=sl,tp=tp,mask=ok); z=np.zeros(ND); z[r]=np.nan_to_num(x); ser[(th,kn,sl,tp)]=z
np.save(CA+'b1.npy',np.array(list(ser.values()))); K=list(ser)
def sr(z,m): q=z[m]; return q.mean()/q.std()*252**.5
def line(nm,z):
    o=[]
    for lab,m in (('全部',ok),('沒台指',N0_&ok),('空手',F0&ok),('11-15/6',ok&(np.array(DATES)<'2015-06-15')),('季線下',ok&(PC<MA60))): 
        q=z[m]; tr=(q!=0).sum(); e=np.cumsum(q); dd=(e-np.maximum.accumulate(np.r_[0,e])[1:]).min(); o.append(f'{lab} 夏普{sr(z,m):.2f} 合計{q.sum():+.1f} 有單{tr} 回落{dd:.1f}')
    print(nm.ljust(26),'｜'.join(o))
line('單一 .2 10:00',ser[(.2,'10:00',.75,1.5)])
A=lambda f:np.mean([ser[k] for k in K if f(k)],axis=0)
line('門檻集成 10:00',A(lambda k:k[1]=='10:00' and k[2:]==(.75,1.5)))
line('時間集成 .2',A(lambda k:k[0]==.2 and k[2:]==(.75,1.5)))
line('門檻×時間',A(lambda k:k[2:]==(.75,1.5)))
line('全部（含停損停利）',A(lambda k:True))
print('各組夏普：列＝門檻、欄＝時間（停損.75 停利1.5）')
for lab,m in (('全部',ok),('沒台指',N0_&ok),('空手',F0&ok),('季線下2011起',ok&(PC<MA60))):
    print(lab); print(pd.DataFrame([[sr(ser[(t,k,.75,1.5)],m) for k in KT] for t in TH],index=TH,columns=list(KT)).round(2).to_string())
print('每筆 ATR：'); 
for lab,m in (('沒台指',N0_&ok),('空手',F0&ok)): print(lab); print(pd.DataFrame([[ser[(t,k,.75,1.5)][m][ser[(t,k,.75,1.5)][m]!=0].mean() for k in KT] for t in TH],index=TH,columns=list(KT)).round(3).to_string())
# 逐年往前挑：每年用過去所有日子（2011 起，全部日子）挑夏普最高的 (門檻,時間)，套到今年沒台指的日子
G=[(t,k,.75,1.5) for t in TH for k in KT]; M=np.array([ser[g] for g in G]); wf=np.zeros(ND)
for y in range(2015,2027):
    past=ok&(Y<y); s_=M[:,past].mean(1)/M[:,past].std(1); b=int(np.argmax(s_)); wf[Y==y]=M[b][Y==y]; print(y,G[b][:2],end=' ')
print(); line('逐年往前挑',wf); y15=ok&(np.array(DATES)>='2015-06-15')
