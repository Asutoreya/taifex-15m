"""台指夜盤後段走很大（訊號同早盤逆勢單）→ 其他期交所商品 08:45→10:00 也拉回嗎？2017/5～2023/3，毛利（各自 ATR）。金融、非金電、個股期那時沒有夜盤。"""
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/prop'); sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/w')
import io,contextlib
with contextlib.redirect_stdout(io.StringIO()): from lib import *; from rev1 import rev
f=lambda x:'%4d筆 %+.3f t%4.1f'%(len(x),x.mean(),tstat(x)) if len(x)>4 else '%d筆'%len(x)
END23=np.array([d<='2023-03-20' for d in DATES]); ks=['TX','TE','TF','XIF','CDF','CCF','DHF','DVF','HSF','CZF','DQF','CHF']
for th in (.35,.5):
    r,s,x=rev(th=th,mask=END23); print('門檻',th,'台指本身（淨）',f(x)); al=[]
    for k in ks:
        q=prod(k); p10=np.where(np.isfinite(q.dC[:,74]),q.dC[:,74],np.nan); j=q.OPJ[r]; good=(j>=0)&(j<=5)&np.isfinite(q.PAp[r])&np.isfinite(p10[r]); y=s*(p10[r]/q.OP[r]-1)/q.PAp[r]; y=y[good]; gp=(s*(q.OP[r]/q.PC0[r]-1)/q.PAp[r])[good]; gp=gp[np.isfinite(gp)]; print('   ',k,'逆勢 08:45→10:00',f(y),'｜開盤已經順著美股跳了 %+.2f ATR'%(-gp.mean()))
