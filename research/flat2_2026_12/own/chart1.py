"""報告的圖：空手日累計報酬（同樣波動），取每段空手結束那天的累計值。數字要和 rank.py 的表對得起來。"""
import warnings; warnings.filterwarnings('ignore')
import sys,io,contextlib,json; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/w')
with contextlib.redirect_stdout(io.StringIO()): from rank import *
full={}; dts=np.array(DATES)
def put(nm,y,idx,sub):   # idx＝這些值對應的 ND 位置
    k=.10/(sub.std()*245**.5); z=np.zeros(ND); np.add.at(z,idx,k*y); full[nm]=z
y=trade([(g,.02),(n,.02)]); m=np.zeros(ND,bool); m[FI]=True; m|=(y!=0); put('兩招當沖',y,np.arange(ND),y[m])
R={r[0]:r[1] for r in rows}; put('抱黃金',R['抱黃金'],FI,R['抱黃金']); put('避險三腳',R['避險三腳（各自 100 日線上才抱）'],FI,R['避險三腳（各自 100 日線上才抱）']); put('抱台指',R['抱台指（近月，隔夜＋日盤）'],FI,R['抱台指（近月，隔夜＋日盤）'])
ends=[min(DIX[d]+1,ND-1) for d,l in zip(FD,last) if l]; ends=sorted(set(ends)); C={k:np.cumsum(v)*100 for k,v in full.items()}
yf=lambda d:round(int(str(d)[:4])+(pd.Timestamp(str(d)).dayofyear-1)/365.25,2)
out=[{'t':2015.45,'s':k,'v':0} for k in C]
for e in ends:
    for k in C: out.append({'t':yf(dts[e]),'s':k,'v':round(float(C[k][e]),1)})
print(len(out),'列；最後',{k:round(float(C[k][-1]),1) for k in C}); 
for k in C: c=C[k]; print(k,'最深回檔 %.1f'%((c-np.maximum.accumulate(np.r_[0,c])[1:]).min()),dts[int((c-np.maximum.accumulate(np.r_[0,c])[1:]).argmin())])
s=','.join("{t:%s,s:'%s',v:%s}"%(r['t'],r['s'],r['v']) for r in out); open('/tmp/claude-0/s/639170154110/scratchpad/w/chart1.js','w').write(s); print(len(s))
