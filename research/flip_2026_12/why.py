"""快速翻轉是怎麼來的（z＝5 天變化，舊的掉出去 z 自己會動），和再加大的話停損一次虧多少。"""
from lib import *
import datetime
fd=sorted(OLDP); nv=np.array([OLDP[d]['net'] for d in fd]); sd=lambda i:np.array([nv[k]-nv[k-5] for k in range(max(5,i-60),i)]).std()
def ev(s):
    out=[];last=None;prev=0
    for i in range(70,len(fd)):
        z=ZP.get(fd[i])
        if z is None: continue
        c=1 if z>=1.5 else -1 if z<=-1.5 else 0
        if c==s and prev!=s: out.append((i,i-last if last is not None else 999))
        if c==-s: last=i
        prev=c
    return out
def third_wed(d): y,m=int(d[:4]),int(d[5:7]); return datetime.date(y,m,1+(2-datetime.date(y,m,1).weekday())%7+14).isoformat()
near=np.array([abs(i-bisect.bisect_left(fd,third_wed(d)))<=5 for i,d in enumerate(fd)])          # 離當月結算日（第三個星期三）5 個交易日內
for s,nm in ((-1,'翻空'),(1,'翻多')):
    E=ev(s); F=[e for e in E if e[1]<=FAST]; W=[e for e in E if e[1]>FAST]; new=np.array([(nv[i]-nv[i-g])/sd(i)*s for i,g in F]); old=np.array([-(nv[i-5]-nv[i-5-g])/sd(i)*s for i,g in F])
    print(f'{nm} 快 {len(F)} 次：z 平均轉了 {np.mean(new+old):.1f}，新的買賣 {new.mean():.1f}、舊的掉出 5 天視窗 {old.mean():.1f}（{old.mean()/np.mean(new+old)*100:.0f}%）')
    for k in (5,10,20): f=lambda E:np.mean([(nv[i]-nv[i-k])/sd(i)*s for i,_ in E]); print(f'   近 {k} 天淨變化（同方向為正，單位＝z 的標準差）：快 {f(F):+.2f}、慢 {f(W):+.2f}')
    print(f'   落在結算日前後 5 個交易日：快 {np.mean([near[i] for i,_ in F])*100:.0f}%、慢 {np.mean([near[i] for i,_ in W])*100:.0f}%、所有日子 {near[70:].mean()*100:.0f}%')
print('放空全倉倍數與停損一次虧（2 ATR）；現在 → 再 ×1.5')
for at in (.015,.02,.03,.037):
    o=[]
    for l,k,mx in (('100 萬以上',1.,99.),('低於 100 萬',swing.SMALL_K,swing.SMALL_MAX)): L=min(swing.lev_cap(1.,at,swing.LEV*k,swing.RISK*k)*S.POST_K,mx); o.append(f'{l} {L:.2f} 倍虧 {L*2*at*100:.0f}% → {L*1.5:.2f} 倍虧 {L*3*at*100:.0f}%')
    print(f'  ATR {at*100:.1f}%：','｜'.join(o))
