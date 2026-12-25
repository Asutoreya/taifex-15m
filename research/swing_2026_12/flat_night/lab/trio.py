"""避險三腳（金、美元、美債10年）趨勢版：均線天數敏感度、每段表現、少一腳會怎樣、成本加倍。"""
from ovfake import *
B50=B if 'B' in globals() else np.array([S(x[1].astype(float)) for x in F_])
def ev(legs,cond=(0,),tv=.10,k=30,cm=1.):
    L=[(R,w,c*cm) for R,w,c in make(legs,tv)]; own=[];D_=[]
    for i,x in enumerate(F_[:k]): m=np.isin(x[3][sd],cond)&(IX>=ds[0]); a=pnl(L,m); z=a[np.isin(x[3],cond)]; own.append([z.mean()/(z.std()+1e-12)*252**.5]+[ (lambda q:q.mean()/(q.std()+1e-12)*252**.5)(a[np.isin(x[3],cond)&(ds>=p)&(ds<q_)]) for p,q_ in(('2000','2005'),('2005','2010'),('2010','2015'),('2015','2020'),('2020','2027'))]); D_.append(np.array(S(x[1]+a))-B50[i])
    return [*np.median(own,0),*np.median(D_,0)]
def L3(sig): return [('GLDx',sig,1),('DXY',sig,1),('f_US10x',sig,1)]
# 美債期貨資料到 2024/3，之後用 IEF 接
R,h,W_=AL['f_US10']; R2,h2,W2=AL['IEF']; late=np.asarray(IX>'2024-03-27'); k_=.0
AL['f_US10x']=(np.where(late,R2,R),h|h2,{s_:np.where(late,W2[s_],W_[s_]) for s_ in W_}); COST['f_US10x']=1.5
cols=['夏普','00-04','05-09','10-14','15-19','20-26','年化+','夏普+','回檔+']
rows={}
for n_ in(20,40,60,80,100,120,150,200,250): rows[f'{n_}日線']=ev(L3(f'站上{n_}日線|L'))
for sg in('60日動能|L','120日動能|L','250日動能|L','均線20/100|L','均線50/200|L','突破100日|L','EWMAC32/128|L','抱著|L'): rows[sg[:-2]]=ev(L3(sg))
print('完全空手時做（30 個假訊號世界的中位）'); print(pd.DataFrame(rows,index=cols).T.round(2).to_string())
rows={}
for nm,l in(('金＋美元',['GLDx','DXY']),('金＋美債',['GLDx','f_US10x']),('美元＋美債',['DXY','f_US10x']),('三腳',['GLDx','DXY','f_US10x']),('只有金',['GLDx']),('只有美元',['DXY']),('只有美債',['f_US10x']),('三腳＋空油',['GLDx','DXY','f_US10x','oil'])):
    legs=[(k,'站上100日線|L',1) if k!='oil' else ('f_CRUDE_W','站上100日線|S',1) for k in l]; rows[nm]=ev(legs)
rows['三腳 成本×3']=ev(L3('站上100日線|L'),cm=3.); print(pd.DataFrame(rows,index=cols).T.round(2).to_string())
rows={}
for c_,nm in(((0,),'完全空手'),((1,),'抱0050'),((2,),'有台指'),((0,1),'沒有台指'),((0,1,2),'每天')): rows[nm]=ev(L3('站上100日線|L'),c_)
print(pd.DataFrame(rows,index=cols).T.round(2).to_string())
pickle.dump((AL,COST),open('align2.pkl','wb'))
