import pickle,numpy as np
PP,A,O=pickle.load(open('/tmp/w/c1.pkl','rb')); R=np.array([p['R'] for p in PP]); F=np.concatenate([np.load('/tmp/w/c2_0.npy'),np.load('/tmp/w/c2_4.npy')]); B=np.array([102.513,2.514,-21.204,63.69,2.116,149.922,2.857]); a=A[~R][:,:7]-B; F=F[:,:,:7]-B; print(F.shape,a.shape)
sc=lambda d:((d[:,1]>=.03)&(d[:,0]>=0)&(d[:,4]>=-1e-3)&(d[:,6]>=-1e-3)); bs=lambda d:d[sc(d),1].max() if sc(d).any() else -9
fb=np.array([bs(x) for x in F]); fc=np.array([sc(x).sum() for x in F]); mb=np.array([x[:,1].max() for x in F])
print('過三關裡最好',bs(a),'假中位',np.median(fb),'追上',np.mean(fb>=bs(a)),'｜種數',sc(a).sum(),np.median(fc),np.mean(fc>=sc(a).sum()),'｜兩項都贏',((a[:,0]>0)&(a[:,1]>0)).mean(),np.median([((x[:,0]>0)&(x[:,1]>0)).mean() for x in F]), '假最大幾個',np.sort(fb)[-8:].round(3))
