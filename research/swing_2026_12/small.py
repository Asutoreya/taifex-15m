from etf2 import *
m=10*36915/10700
print('今天級距：現行 vs 建議（補槓桿10%＋0050波動1%）')
for cap in(4e5,6e5,1e6,2e6):
    for tool,nm in(('m','微台'),('h','微台＋正2')):
        a,lv=sim2(tool,cap=cap,mult=m); b,_=sim2(tool,cap=cap,mult=m,mode=1,SW=vs(.01))
        sa,sb=st(a),st(b); y1=252
        print(f"{cap/1e4:.0f}萬 {nm}: 現行 {sa['cagr']:.1f}%/{sa['sh']:.2f}/{sa['dd']:.1f}（{sa['fin']:.0f}萬）建議 {sb['cagr']:.1f}%/{sb['sh']:.2f}/{sb['dd']:.1f}（{sb['fin']:.0f}萬）")
print('每個起點開始只跑 1 年（今天級距、40 萬）：')
for tool in('m','h'):
    r=[]
    for s in range(S0,S1-252,21):
        v,_=sim2(tool,mult=10*36915/C[s],s0=s,s1=s+252); r.append(v[-1]-1)
    r=np.array(r)*100; print(tool,'第一年報酬 中位',np.median(r).round(1),'平均',r.mean().round(1),'25%',np.percentile(r,25).round(1),len(r))
a=[];b=[]
for s in range(S0,S1-252,21):
    a.append(sim2('m',mult=10*36915/C[s],s0=s,s1=s+252)[0][-1]); b.append(sim2('h',mult=10*36915/C[s],s0=s,s1=s+252)[0][-1])
a,b=np.array(a),np.array(b); print('混搭贏的起點比例',np.mean(b>a).round(2),'中位差',np.median((b-a)*100).round(1))
print('現在（12/16）：指數',C[-1],'ATR',A[-1].round(0)); P=C[-1];a1=A[-1]
for cap in(4e5,6e5,8e5,1e6,1.5e6,2e6):
    for k in(1,.5):
        L_=min(2.5,.15/(2*a1/P)); q=int(cap*L_*k/(P*10)); print(f'{cap/1e4:.0f}萬 size{k}: 目標槓桿{L_*k:.2f} 口數{q} 實際{q*P*10/cap:.2f} 停損虧{q*2*a1*10/cap*100:.1f}% 正2補 {(L_*k-q*P*10/cap)*cap/2:,.0f}元')
print('1 口也買不到的最低資金(全倉/半倉)', 2*a1*10/.15, 2*a1*10/.15*2)
