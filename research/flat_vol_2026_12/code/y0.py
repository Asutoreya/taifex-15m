import warnings; warnings.filterwarnings('ignore')
import sys; sys.path.insert(0,'/tmp/w/s/w')
from sz0 import *
YS=range(2015,2027)
def yt(r,x): return pd.Series(x).groupby(YR[r]).agg(['size','sum',lambda v:(v>0).mean()])
G=gap10(mask=NOPOS); N=night(mask=NF); GA=gap10(mask=ok); NA=night()
