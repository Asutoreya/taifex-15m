"""假設 A 續：抱著多單時外資轉空（z≤−1.5）但資料晚到；以及補倉／補口數。"""
import sys,os,json,shutil,copy
sys.dont_write_bytecode=True
S='/tmp/claude-0/s/639170154110/scratchpad/'; R=S+'ver/repo/'
sys.path[:0]=[R,R+'tools']
for k in ('NTFY_TOPIC','SWING_LIVE','SWING_CAPITAL','SWING_SMALL'): os.environ.pop(k,None)
import swing,signals,foreign,opt_foreign
# 直接用合成的 K 線測 step()：有部位、收盤後 z 還沒到 → 之後到了
bars=swing.add_atr([{'d':'2026-11-%02d'%d,'o':40000,'h':40300,'l':39700,'c':40000+20*d} for d in range(2,31) if d%7 not in (0,1)])
D=[b['d'] for b in bars]; last=D[-1]; prev=D[-2]
def st():
    s={'lastBar':D[-4],'pos':None,'pending':{'action':'enter','signalDate':D[-4],'z':1.8,'oz':None,'why':'x','atr':600,'close':40000,'size':1.0,'filter':None},'trades':[]}
    return s
def run(seq):
    s=st()
    for z in seq:
        ev=swing.step(s,bars,z,{},None,2.5,.15)
    return s
full={D[-4]:1.8,D[-3]:.5,D[-2]:.3,last:-2.0}; part={k:v for k,v in full.items() if k!=last}
a=run([full]); b=run([part,full])
print('準時：部位',bool(a['pos']),'pending',a['pending']); print('晚到：部位',bool(b['pos']),'pending',b['pending'],'← 出場訊號不見了' if not b['pending'] else '')
