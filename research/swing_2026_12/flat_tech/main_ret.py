import sys, os; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','health'))
import common as CM, json
W=os.environ.get('TECHW',os.path.join(os.path.dirname(os.path.abspath(__file__)),'_cache'))+'/'      # common 裡也有 W，要放在後面
out={}
for seg in ('old','new'):
    A_=CM.acc(seg); out[seg]=dict(ds=[x[0] for x in A_],r=[float(v) for v in CM.daily(A_)])
    print(seg,len(A_),A_[0][0],A_[-1][0])
json.dump(out,open(W+'main_ret.json','w'))
