"""規格 1 的 d（前半）：抱 0050 的晚上再加這張單，最差那幾晚會不會更糟。單位：帳戶 %。短單用停損一次賠 2%（0.75 ATR）、不取整數。"""
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/ver/s3'); sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/ver/s1')
from q1b import *
from acct import e0
import csv
W={r['date']:float(r['w0050']) for r in csv.DictReader(open(S+'w/pack/state.csv'))}
j=EM.index(30); k=QM.index(30); l=SL.index(.75); X=.02
rows=[]
for t in T:
    if not t['us'] or t['gap']!=1 or t['cat']!='0050': continue
    a,b=e0.get(t['ev']),e0.get(t['d']); w=W.get(t['ev'],0.); g50=(b[0] or b[3])/a[3]-1 if a and b else np.nan
    q=t['qo'][k]; s=1 if q>0 else -1; on=abs(q)>.15 and t['G']*q>0; ent=t['E'][j]; vv=t['A']/ent; lev=X/(.75*vv)
    r=t['R'][j,0 if s>0 else 1,l] if on else 0.; pnl=r*X/.75*100
    rows.append(dict(ev=t['ev'],on=on,s=s if on else 0,w=w,g=g50*w*100,pnl=pnl,lev=lev if on else 0,vv=vv,r=r,stop=t['X'][j,0 if s>0 else 1,l] if on else 0,
        rest=(t['o8']/ent-1)*100,pre=(ent/t['C0']-1)*100,lo=(t['lo']*t['A']/ent)*100,gap5=(t['o8']/t['c5']-1)*100))
g=np.array([x['g'] for x in rows]); p=np.array([x['pnl'] for x in rows]); on=np.array([x['on'] for x in rows]); s=np.array([x['s'] for x in rows]); tot=g+p
print('抱 0050、隔天開的晚上',len(rows),'做單',on.sum(),'（多',(s>0).sum(),'空',(s<0).sum(),'）；0050 權重 平均',round(np.mean([x['w'] for x in rows]),2))
f=lambda a:np.round(np.sort(a)[:8],2)
print('只抱 0050：最差 8 晚（帳戶 %）',f(g)); print('加上這張單：最差 8 晚',f(tot)); print('做單那幾晚 只看 0050 最差',f(g[on]),'加上單',f(tot[on]))
print('最差 5% 平均：只抱',round(np.sort(g)[:int(.05*len(g))].mean(),2),'加單',round(np.sort(tot)[:int(.05*len(g))].mean(),2),'；標準差',round(g.std(),3),'→',round(tot.std(),3))
print('做多的單：和 0050 隔夜損益相關',round(np.corrcoef(p[s>0],g[s>0])[0,1],2),'；做空',round(np.corrcoef(p[s<0],g[s<0])[0,1],2))
o=np.argsort(tot)[:8]
for i in o: x=rows[i]; print('  ',x['ev'],{1:'做多',-1:'放空',0:'沒做單'}[x['s']],'0050 w',x['w'],'0050 %.2f 單 %.2f 合計 %.2f'%(x['g'],x['pnl'],x['g']+x['pnl']),'停損' if x['stop'] else '','槓桿 %.1f'%x['lev'])
L_=np.array([x['lev'] for x in rows if x['on']]); wl=np.array([x['lev']+x['w'] for x in rows if x['s']>0]); print('單的槓桿（2%% 停損、不取整數）平均 %.2f 中位 %.2f 最大 %.2f；做多那幾晚 0050＋單 平均 %.2f 最大 %.2f'%(L_.mean(),np.median(L_),L_.max(),wl.mean(),wl.max()))
# 05:00→08:45 沒交易的缺口（全部隔天就開的晚上）
A=[t for t in T if t['gap']==1]; g5=np.array([(t['o8']/t['c5']-1)*100 for t in A]); ga=np.array([(t['o8']-t['c5'])/t['A'] for t in A]); r8=np.array([(t['o8']/t['E'][j]-1)*100 for t in A]); 
print('2017/5 起隔天就開的晚上',len(A),'：05:00→08:45 最大跌',np.round(np.sort(g5)[:5],2),'% 最大漲',np.round(np.sort(g5)[-5:],2),'；22/23:00→08:45 最大跌',np.round(np.sort(r8)[:5],2),'最大漲',np.round(np.sort(r8)[-3:],2)); i=np.argsort(g5)[:5]; print('  日子',[(A[x]['d'],A[x]['cat'],round(g5[x],1)) for x in i])
print('停損被穿過（夜盤跳過停損價）最差 r',round(min(t['R'][j,d,l] for t in A for d in(0,1)),2),'（正常停損約 −0.77）；整批裡 r<−0.85 的',sum(t['R'][j,d,l]<-.85 for t in A for d in(0,1)),'/',2*len(A))
