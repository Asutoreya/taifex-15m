import pickle,numpy as np,itertools
D=pickle.load(open('ens.pkl','rb'))
def S(r): v=np.cumprod(1+r); return np.array([(v[-1]**(252/len(r))-1)*100,r.mean()/r.std()*252**.5,(v/np.maximum.accumulate(np.r_[1.,v])[1:]-1).min()*100])
g=lambda s,l,w=60,p=1.5,q=1.5:D[(s,l,w,p,q)][0]
for s in('old','new'):
    print(s,'單一參數'); 
    for l in(3,4,5,6,7,8): print('  z%d天 年化%.1f 夏普%.2f 回檔%.1f 筆數%d'%(l,*S(g(s,l)),D[(s,l,60,1.5,1.5)][1]))
    sets={'4/5/6 天各 1/3':[(l,60,1.5,1.5) for l in(4,5,6)],'3～7 天各 1/5':[(l,60,1.5,1.5) for l in range(3,8)],'5 天、門檻 1.25/1.5/1.75':[(5,60,p,p) for p in(1.25,1.5,1.75)],'9 組(4/5/6×門檻)':[(l,60,p,p) for l in(4,5,6) for p in(1.25,1.5,1.75)],'81 組平均':[(l,w,p,q) for l in(4,5,6) for w in(40,60,90) for p in(1.25,1.5,1.75) for q in(1.25,1.5,1.75)],'162 組(3～8天)平均':[(l,w,p,q) for l in range(3,9) for w in(40,60,90) for p in(1.25,1.5,1.75) for q in(1.25,1.5,1.75)]}
    for nm,ks in sets.items():
        X=np.array([D[(s,)+k][0] for k in ks]); ind=np.array([S(x) for x in X]); m=S(X.mean(0)); lv=np.median(X.std(1))/X.mean(0).std(); m2=S(X.mean(0)*lv); print('  %-22s 分散後 年化%.1f 夏普%.2f 回檔%.1f｜成員中位 %.1f %.2f %.1f｜放大到同波動(×%.2f) %.1f %.2f %.1f'%(nm,*m,*np.median(ind,0),lv,*m2))
    # 隨便挑一組參數 vs 分散：三份隨機抽
    rng=np.random.default_rng(0); ks=sets['81 組平均']; X=np.array([D[(s,)+k][0] for k in ks]); one=np.array([S(x) for x in X]); tri=np.array([S(X[rng.choice(81,3,replace=False)].mean(0)) for _ in range(500)]); print('  隨機 1 組：夏普 %s 回檔 %s'%(np.percentile(one[:,1],[5,25,50,75]).round(2),np.percentile(one[:,2],[5,25,50]).round(1)),'隨機 3 組平均：夏普 %s 回檔 %s'%(np.percentile(tri[:,1],[5,25,50,75]).round(2),np.percentile(tri[:,2],[5,25,50]).round(1)))
