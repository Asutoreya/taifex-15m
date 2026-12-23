"""各種「行情差」標準：①差的時候規則真的比較差嗎 ②差的時候打 8 折，比「一律少一點」好嗎。"""
from states import *
import pickle, json
F,NBN,NBO=pickle.load(open(CACHE+'/regime.pkl','rb')); q=json.load(open(os.path.join(SEED,'_seed_full.json')))
N,O=real('new'),real('old'); EL=np.mean([x['r10'] for x in F],0); ENV={'new':(q['nd'],q['ne']),'old':(q['od'],q['oe']),'long':(F[0]['d'],EL)}
ys=[i for i,d in enumerate(F[0]['d']) if i==0 or d[:4]!=F[0]['d'][i-1][:4]]; WINS=[(i,i+1260) for i in ys if i+1260<=len(F[0]['d'])]
def hit(r,L=-35): return np.mean([mdd(r[a:b])<=L for a,b in WINS])
def ev(fn,lab):
    """fn(x, 哪一段)→新的每天報酬。和「同樣平均倍數、但不分時機」比。"""
    o={}; row=[lab]
    for nm,X in(('new',[N]),('old',[O]),('nbn',NBN),('nbo',NBO),('long',F)):
        A=[]
        for x in X:
            seg='long' if nm=='long' else 'new' if nm in('new','nbn') else 'old'; r=fn(x,seg); pos=np.array([h is not None for h in x['h']]); d=x['r10']-x['r8']; w=np.sum((x['r10']-r)*np.sign(d))/max(1e-12,np.sum(np.abs(d))); f=x['r10']*(1-w)+x['r8']*w      # w＝被打折的比例（用幅度加權）；f＝不分時機、平均打折
            A.append((cagr(r),sh(r),mdd(r),cagr(f),sh(f),mdd(f),w)+((hit(r),hit(f)) if nm=='long' else ()))
        o[nm]=np.array(A)
    return o
def show(lab,o):
    n,ol,a,b,l=(o[k] for k in('new','old','nbn','nbo','long')); m=lambda x,i:np.median(x[:,i])
    print(f"{lab:26s}｜打折 {n[0,6]*100:3.0f}/{ol[0,6]*100:3.0f}/{m(l,6)*100:3.0f}%｜新 {n[0,0]:5.1f} {n[0,2]:5.1f}（平均打折 {n[0,3]:5.1f} {n[0,5]:5.1f}）｜81組夏普勝 {np.mean(a[:,1]>a[:,4])*100:3.0f}/{np.mean(b[:,1]>b[:,4])*100:3.0f}%｜長期 年化 {m(l,0):4.1f} vs {m(l,3):4.1f} 回檔 {m(l,2):5.1f} vs {m(l,5):5.1f} 5年碰−35 {np.mean(l[:,7])*100:3.0f} vs {np.mean(l[:,8])*100:3.0f}% 夏普勝 {np.mean(l[:,1]>l[:,4])*100:3.0f}%")
if __name__=='__main__':
    # ① 差的時候，規則每筆平均
    print('狀態：台指部位在「差／不差」時進場，每天報酬換算一年（真實新段、舊段、假訊號長期）')
    def ann(X,stt):
        g={True:[],False:[]}
        for x in X:
            for i,s in enumerate(x['h']):
                if s: g[bool(stt.get(s))].append(x['r10'][i])
        return [round(np.mean(v)*25200) if len(v)>40 else None for v in(g[True],g[False])]+[round(len(g[True])/max(1,len(g[True])+len(g[False]))*100)]
    for k in MK: print(f"{k:24s} 81組新段 {ann(NBN,MK[k])} 81組舊段 {ann(NBO,MK[k])} 長期假訊號 {ann(F,MKL[k])}")
    print(); show('一律 8 折',ev(lambda x,s:x['r8'],'')); show('不打折',ev(lambda x,s:x['r10'],''))
    for k in MK: show(k,ev(lambda x,s,k=k:mix(x,(MKL if s=='long' else MK)[k].get),k))
    for dq,bk in((.05,.0),(.1,.0),(.1,.05),(.15,.0),(.15,.05),(.15,.1),(.2,.0),(.2,.1),(.25,.1)): show(f'帳戶回檔 {dq:.0%} 起、回到 {bk:.0%} 內',ev(lambda x,s,a=dq,b=bk:dd_switch(x,a,b),''))
    for n in(60,120,250): show(f'規則近 {n} 天賠錢',ev(lambda x,s,n=n:mix(x,own(x,n).get),''))
    for n in(60,120,250):
        E={s:env_state(e,d,n) for s,(d,e) in ENV.items()}; show(f'環境近 {n} 天 <0',ev(lambda x,s,E=E:mix(x,E[s].get),''))
