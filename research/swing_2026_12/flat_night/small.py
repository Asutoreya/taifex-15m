"""帳戶低於 100 萬（1.5 倍、最多 3.75 倍）從頭到尾都用的話，2018/8 起回測（含行情差 0.8；40 萬、今天的指數級距）。頁面和 signals.py HIST 的 acctDDS 用。"""
import sys,os,json; sys.path.insert(0,os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from live_backtest import *
Q,tx,sx=rules(small=True); r=line('小帳戶 1.5 倍（含行情差 0.8）',account(Q,tx,mult=10*36915/10700)); json.dump({k:round(float(v),2) for k,v in r.items()},open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'small.json'),'w'))
