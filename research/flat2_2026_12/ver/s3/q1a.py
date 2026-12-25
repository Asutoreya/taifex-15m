"""規格 1 的 a：把規格表格裡每個數字重算一次。"""
import pickle,numpy as np,collections,csv,sys
S='/tmp/claude-0/s/639170154110/scratchpad/'; T,QM,EM,SL=pickle.load(open(S+'ver/s3/tab.pkl','rb')); COST=.00025
def st(x):
    x=np.asarray(x,float); n=len(x)
    if n<3: return f'{n:4d} 筆'
    c=np.cumsum(x); dd=(c-np.maximum.accumulate(np.r_[0,c])[1:]).min(); return f'{n:4d} 筆 勝率 {(x>0).mean()*100:3.0f}% 平均 {x.mean():+.3f} t {x.mean()/x.std(ddof=1)*n**.5:5.2f} 合計 {x.sum():+6.1f} 最大回落 {dd:5.1f}'
def pick(cat=None,side=0,qm=30,qt=.15,gt=0.,em=None,sl=.75,fri=False,cost=1.,rows=False,G='G',src=None):
    """side：+1 同向、−1 反向、0 不分。cost：成本倍數。"""
    j=EM.index(em or qm); k=QM.index(qm); l=SL.index(sl); o=[]
    for t in (src or T):
        if not t['us'] or (not fri and t['gap']!=1): continue
        if cat and t['cat'] not in cat: continue
        q=t['q'][k]; g=t[G]
        if not abs(q)>qt: continue
        if side and (not np.isfinite(g) or not abs(g)>gt or np.sign(g)*np.sign(q)!=side): continue
        r=t['R'][j,0 if q>0 else 1,l]-(cost-1)*COST*t['E'][j]/t['A']; o.append((t,r,1 if q>0 else -1,t['X'][j,0 if q>0 else 1,l]) if rows else r)
    return o
if __name__=='__main__':
    Z=('0050',)
    print('【抱 0050 的晚上】'); a=pick(Z,1,rows=True); r=np.array([x[1] for x in a]); print('同向',st(r)); y=np.array([x[0]['y'] for x in a])
    print('  前段',st(r[y<=2021])); print('  後段',st(r[y>=2022])); print('  拿掉最好 5 筆',st(np.sort(r)[:-5])); print('  成本加倍',st(pick(Z,1,cost=2))); print('  停損 0.5',st(pick(Z,1,sl=.5))); print('  不設停損',st(pick(Z,1,sl=9.)))
    print('  不加條件',st(pick(Z,0))); print('  反向',st(pick(Z,-1)))
    print('  用調整後近月收盤算 G：',st(pick(Z,1,G='Gadj')))
    for f,nm in((False,'不含週五'),(True,'含週五')): print('全部晚上',nm,'同向',st(pick(None,1,fri=f)),'｜反向',st(pick(None,-1,fri=f)))
    print('完全空手 同向',st(pick(('空手',),1)),'｜反向',st(pick(('空手',),-1)))
    print('  延後',{m-30:(round(np.mean(pick(Z,1,em=m)),3),len(pick(Z,1,em=m))) for m in(30,31,33,35,40,45)})
    s=np.array([x[2] for x in a]); print('  做多',st(r[s>0]),'｜放空',st(r[s<0])); print('  碰停損',sum(x[3] for x in a),'次')
    print('  逐年',{int(k):(round(r[y==k].sum(),1),int((y==k).sum())) for k in np.unique(y)})
    m=w=0
    for v in r: w=w+1 if v<=0 else 0; m=max(m,w)
    print('  最多連虧',m); pickle.dump([(x[0]['ev'],x[2],x[1]) for x in a],open(S+'ver/s3/mine50.pkl','wb'))
