from fast import *
names,off,I,S_,D_,X,E,F_=load(); e1=np.ones(ND,np.int64); t=time.time(); T=tstats(off,I,S_,D_,X,E,F_,e1,NC,0,ND); T=tstats(off,I,S_,D_,X,E,F_,e1,NC,0,ND); np.save('fast_T.npy',T); print('一輪',round(time.time()-t,2),'秒',flush=True)
def summ(T):
    a=np.where(T[:,:,0]>=80,T[:,:,2],np.nan); f=np.where(T[:,:,4]>=60,T[:,:,6],np.nan); return np.nanmax(a,1),np.nanmedian(a,1),np.nanmax(f,1),np.nanmedian(f,1)
import warnings; warnings.filterwarnings('ignore')
real=summ(T); K=int(sys.argv[1]); out=np.full((K,4),np.nan); q=[]; t=time.time()
for k in range(K):
    eps=np.random.default_rng(5000+k).choice(np.array([-1,1]),ND); s=summ(tstats(off,I,S_,D_,X,E,F_,eps,NC,0,ND)); out[k]=[np.nanmax(v) for v in s]
    if k%100==99: print(k+1,round(time.time()-t),'秒',flush=True)
np.save('null2.npy',out); 
lab=['全部·最好的停損停利','全部·16 組中位數','空手·最好的停損停利','空手·16 組中位數']
print('\n亂丟方向時「1,092 種裡最好的 t」的分布（50/90/95/99%）'); 
for j,l in enumerate(lab): print('%-22s'%l,np.percentile(out[:,j],[50,90,95,99]).round(2),'｜真實最好',round(np.nanmax(real[j]),2))
for j,l in enumerate(lab):
    r=real[j]; o=np.argsort(-np.nan_to_num(r,nan=-9))[:25]; print('\n==',l,'（p＝做了 1,092 種測試後的校正機率）')
    for m in o: print('  t %.2f p %.3f  %s'%(r[m],(out[:,j]>=r[m]).mean(),names[m][1]))
