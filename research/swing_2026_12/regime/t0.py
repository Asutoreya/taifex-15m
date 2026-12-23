from base import *
import pickle
if __name__=='__main__':
    for s in('new','old'):
        x=real(s); print(s,len(x['d']),'年化',round(cagr(x['r10']),1),round(cagr(x['r8']),1),'Sh',round(sh(x['r10']),2),'回檔',round(mdd(x['r10']),1),round(mdd(x['r8']),1),'有部位 %.0f%%'%(np.mean([h is not None for h in x['h']])*100))
    with Pool(2) as P: F=P.map(fake,range(100),chunksize=5); NBN=P.starmap(real,[('new',p) for p in NB],chunksize=9); NBO=P.starmap(real,[('old',p) for p in NB],chunksize=9)
    pickle.dump((F,NBN,NBO),open(CACHE+'/regime.pkl','wb'))
    print('假訊號 2000～2026 年化中位 %.1f 回檔中位 %.1f；8 折 %.1f %.1f'%(np.median([cagr(x['r10']) for x in F]),np.median([mdd(x['r10']) for x in F]),np.median([cagr(x['r8']) for x in F]),np.median([mdd(x['r8']) for x in F])))
