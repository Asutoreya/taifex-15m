"""選擇權單獨進場的單 vs 外資期貨進場的單：各自成績、最好的單是哪一種、鄰近參數下選擇權訊號加了多少。"""
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/ver/s1')
from acct import *
from multiprocessing import Pool
R_,tx,st0=bt('new'); T_=R_['txL'][1]; A=A2(R_,tx,st0); r=dict(zip([a[0] for a in A],daily(A))); ks=sorted(r)
def g(t): return np.exp(sum(np.log1p(r[d]) for d in ks if t['entryDate']<=d<t['exitDate'] or (d==t['exitDate'] and '停損' in t['why'])))-1
rows=[(round(g(t)*100,1),t['entryDate'],t['exitDate'],'期貨' if '外資期貨' in t['entryWhy'] else '選擇權',t['size'],round(t['wR'],2)) for t in T_]
for k in('期貨','選擇權'):
    q=[x for x in rows if x[3]==k]; w=np.array([x[5] for x in q]); print(k,len(q),'筆 勝率',round((w>0).mean()*100),'% 平均 wR',w.mean().round(2),'中位',np.median(w).round(2),'；拿掉最好 1／2 筆後平均',np.sort(w)[:-1].mean().round(2),np.sort(w)[:-2].mean().round(2),'；對數報酬占多單',round(sum(np.log1p(x[0]/100) for x in q)/sum(np.log1p(x[0]/100) for x in rows)*100),'%')
print('最好 8 筆',sorted(rows,reverse=True)[:8])
print('選擇權單逐年',{y:(sum(1 for x in rows if x[3]=='選擇權' and x[1][:4]==y),round(sum(x[5] for x in rows if x[3]=='選擇權' and x[1][:4]==y),1)) for y in sorted({x[1][:4] for x in rows})})
def f(a):
    p,opt=a; z_,o_=zz(p); R1,t1,s1=bt('new',z_,o_ if opt else {}); return st3(A2(R1,t1,s1))
if __name__=='__main__':
    with Pool(2) as P: a=np.array(P.map(f,[(p,1) for p in NB],chunksize=6)); b=np.array(P.map(f,[(p,0) for p in NB],chunksize=6))
    print('81 組鄰近：有選擇權訊號 中位',np.median(a,0).round(2),'｜沒有',np.median(b,0).round(2),'｜有比沒有好的組數（年化、夏普、回檔）',((a[:,0]>b[:,0]).sum(),(a[:,1]>b[:,1]).sum(),(a[:,2]>b[:,2]).sum()))
