from slib import *
import time
for seg in('new','old'):
    t=time.time(); C=Ctx(seg); print(seg,m3(C.base),C.st,C.D[-1],len(C.R['txL'][1]),len(C.R['runs']),time.time()-t)
print(sorted(FS.index)[0],sorted(FS.index)[-1],len(FS), sorted(ZT)[0],sorted(ZO)[0])
