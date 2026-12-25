import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/w')
from base_short import *
f=pd.read_csv(PK+'free.csv').set_index('date'); NF=np.zeros(ND,bool)
for d,r in f.iterrows():
    if d in DIX and r.nfree and r.nextcal and r.usopen: NF[DIX[d]]=True
if __name__=='__main__':
    for sl in (.75,.5):
        r,s,x,R=night(mask=NF,sl=sl); print(desc(x,'night 線上條件 停損%.2f '%sl)); r,s,x,R=gap10(mask=NOPOS,sl=sl); print(desc(x,'gap10 停損%.2f '%sl)); r,s,x,R=gap10(mask=FLAT,sl=sl); print(desc(x,'gap10 完全空手 停損%.2f '%sl))
