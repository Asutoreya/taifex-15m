"""動態規劃：每個資金大小、每月 +2 萬、還剩幾年 → 最適合幾倍。先找「不投入時剛好選 1 倍」的保守程度（γ），再看加上每月 2 萬後倍數怎麼隨資金變。"""
from c2 import *
KK=(.5,.8,1.,1.25,1.5,1.75,2.,2.5,3.); CAPS=(10,20,30,40,50,75,100,150,200,300,500,1000,3000)
def kc(D,g,Y,add):
    gr,pol=dp(D,Y,g,add,grid=np.exp(np.linspace(np.log(3),np.log(20000),120)),S=2500); p=pol[-1]; return [float(p[np.searchsorted(gr,c)]) for c in CAPS]
if __name__=='__main__':
    print('資金（萬）        ',' '.join('%5d'%c for c in CAPS))
    for w,G in (('B',(3,4,5)),('C',(1.5,2,3)),('D',(1,))):
        D=world(w,3000,1260,seed=11)
        for g in G:
            print('世界%s γ=%.1f 不投入時 ×%.2f'%(w,g,kc(D,g,5,0.)[6]))
            for Y in (3,5): print('   每月+2萬、%2d 年'%Y,' '.join('%5.2f'%k for k in kc(D,g,Y,2.)),flush=True)
