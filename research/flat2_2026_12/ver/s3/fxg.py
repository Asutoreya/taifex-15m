"""外國指數：整片參數（G 門檻 0～.3 × Q 門檻 .05～.2 × 15～75 分 × 停損）的中位數，同向、反向、差。只看隔天就開盤的晚上。"""
import sys,warnings; warnings.simplefilter('ignore'); sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/ver/s3')
from fxa import *
n1=lambda z,w:(z['gc'] if w==0 else z['go'])==1
def g(ks,tab,f):
    a=[]
    for m in(15,20,30,45,60,75):
        for qt in(.05,.1,.15,.2):
            for gt in(0,.1,.2,.3):
                for sl in(.5,.75,1.0):
                    o=get(ks,tab,qm=m,qt=qt,gt=gt,sl=sl,f=f); s=o[:,1]>0; a.append((o[s,0].mean(),o[~s,0].mean()))
    a=np.array(a); return f'同向 中位 {np.median(a[:,0]):+.3f}（正的 {np.mean(a[:,0]>0)*100:3.0f}%）反向 {np.median(a[:,1]):+.3f}（{np.mean(a[:,1]>0)*100:3.0f}%）差 {np.median(a[:,0]-a[:,1]):+.3f}（同向較好 {np.mean(a[:,0]>a[:,1])*100:3.0f}%）'
for tab in('clk','own'):
    print('==','和台指一樣的時鐘' if tab=='clk' else '自己的收盤→美股開盤→自己隔天開盤')
    for lab,f in(('台股季線上',lambda z,w:n1(z,w)&z['tw']),('台股季線下',lambda z,w:n1(z,w)&~z['tw'])):
        for nm,ks in(('美股 3',US),('亞洲 2',AS))+((('歐洲 3',EU),) if tab=='own' else ()): print(' ',lab,nm,g(ks,tab,f),flush=True)
