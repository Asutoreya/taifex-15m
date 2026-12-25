from us_grid import *
def tt(x): x=x[np.isfinite(x)]; return '%+.3f/%2.0f%%/t%4.1f/n%4d'%(x.mean(),(x>0).mean()*100,x.mean()/x.std()*len(x)**.5,len(x))
dts={k:pd.to_datetime(np.load(OUT+k+'.npz')['dates']) for k in SP}
for m0,th in((15,.15),(30,.15),(30,.2),(45,.2),(60,.2)):
    A_={'下':[],'上':[]}
    for k in SP:
        q=Z[k]; r,x=sim(q[0],q[1],q[2],q[3],m0,th,.75,0.,q[0].shape[1]-3,.00015); y=np.asarray(dts[k].year); e=y<=2015
        print(m0,th,'%-10s 台股季線下 05-15 %s 16-20 %s ｜季線上 %s'%(k,tt(x[q[4]&e]),tt(x[q[4]&~e]),tt(x[q[5]])))
        if k in('SPX500_USD','NAS100_USD','US2000_USD'): A_['下'].append(pd.Series(np.where(q[4],x,np.nan),dts[k])); A_['上'].append(pd.Series(np.where(q[5],x,np.nan),dts[k]))
    for l in A_: a=pd.concat(A_[l],axis=1).mean(axis=1).dropna(); print('   美股三個同一天平均 季線'+l,tt(a.values),'05-10',tt(a[:'2010'].values),'11-15',tt(a['2011':'2015'].values),'16-20',tt(a['2016':].values))
