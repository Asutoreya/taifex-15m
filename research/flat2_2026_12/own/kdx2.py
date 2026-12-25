from kdx import *
import glob
ix={'TX','MTX','TE','TF','XIF','T5F','GTF','ZEF','ZFF','UDF','SPF','UNF','UKF','TJF','GDF','TGF','BRF','RTF','RHF','XEF','XJF','XBF','XAF','SHF','SOF','BTF','E4F','F1F','NYF','OAF'}
ks=[os.path.basename(f)[2:-4] for f in sorted(glob.glob(PK+'p_*.npz'))]; ks=[k for k in ks if k not in ix]; al=[]; per=[]
for k in ks:
    try: q=prod(k); R=kdtr(q)
    except Exception as e: continue
    if len(R)<60: continue
    x=R[:,3]-.0012/R[:,4]; per.append((k,len(x),R[:,3].mean(),x.mean(),tstat(x))); al.append(np.c_[R,np.full(len(R),len(per)-1)])
P=pd.DataFrame(per,columns=['k','n','gross','net','t']).sort_values('gross'); print(len(P),'檔 毛利中位 %+.3f 正的比例 %.0f%%；淨利中位 %+.3f 正的 %.0f%%'%(P.gross.median(),100*(P.gross>0).mean(),P.net.median(),100*(P.net>0).mean())); print(P.tail(8).to_string(index=False)); print(P.head(5).to_string(index=False)); print(P[P.k.isin(['CDF','QFF','DHF','DVF','CCF','DEF','CKF'])].to_string(index=False))
A_=np.concatenate(al); d=A_[:,0].astype(int); day=pd.Series(A_[:,3]).groupby(d).mean(); dn=pd.Series(A_[:,3]-.0012/A_[:,4]).groupby(d).mean(); i=day.index.values
print('以天為單位（同一天的單平均）毛利 %+.3f t%4.1f；淨 %+.3f t%4.1f；%d 天'%(day.mean(),tstat(day.values),dn.mean(),tstat(dn.values),len(day)))
for lab,m in (('季線下',BELOW[i]),('季線上',~BELOW[i]),('空手',STATE[i]=='flat'),('11-14',YR[i]<=2014),('15-18',(YR[i]>=2015)&(YR[i]<=2018)),('19-23',YR[i]>=2019)): print('  ',lab,'毛 %+.3f t%4.1f 淨 %+.3f t%4.1f n%d'%(day.values[m].mean(),tstat(day.values[m]),dn.values[m].mean(),tstat(dn.values[m]),m.sum()))
