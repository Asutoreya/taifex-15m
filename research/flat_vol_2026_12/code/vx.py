"""早盤單、夜盤單的每筆 ATR，依波動（ATR%、VIX）、季線、跳空大小分組；用全部日子（2011 起／2017 起）。"""
import sys; sys.path.insert(0,'/tmp/w/s/w')
from sz0 import *
v=pd.read_csv('/home/user/taifex-15m/data/vix_1d.csv'); v=pd.Series(v.close.values,index=pd.to_datetime(v[v.columns[0]])); VX=v.reindex(pd.to_datetime(PREVD),method='ffill').values   # 台股前一個交易日那天的美股收盤（當天 08:45 前已知）
old=pd.read_csv(S+'world/yahoo_us/y_us_vix.csv',parse_dates=['date']).set_index('date').close; w=pd.concat([old[old.index<v.index[0]],v]); w=w[~w.index.duplicated()].sort_index(); VX=w.reindex(pd.to_datetime(PREVD),method='ffill').values
VN=pd.Series(VX).shift(0).values; AP=PA/PC*100