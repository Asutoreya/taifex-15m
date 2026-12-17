"""用真的 00631L（正2）開高低收做多單，和微台比。"""
from sl import *
from base import etf_yahoo
E2=etf_yahoo('00631l'); o2=np.full(n,np.nan); c2=o2.copy()
for i,d in enumerate(D):
    if d in E2: o2[i],c2[i]=E2[d][0],E2[d][3]
r2=c2[1:]/c2[:-1]-1; rt=C[1:]/C[:-1]-1
if __name__=='__main__':
    bad=[(D[i+1],round(r2[i]*100,1),round(rt[i]*200,1)) for i in range(S0,n-1) if not np.isnan(r2[i]) and abs(r2[i]-2*rt[i])>.03]; print('正2 和 2×台指差 >3% 的日子',len(bad),bad[:12])
    on=[(D[i],round((o2[i]/c2[i-1]-1)*100,1),round((O[i]/C[i-1]-1)*200,1)) for i in range(S0,n) if not np.isnan(o2[i]) and abs((o2[i]/c2[i-1]-1)-2*(O[i]/C[i-1]-1))>.025]; print('開盤差 >2.5%',len(on),on[:12])
    print('缺資料',[D[i] for i in range(S0,n) if np.isnan(c2[i])])
def sim2(tool,cap=400000.,mult=10.,fut_first=True,lmax=2.5,risk=.15,ENT=ENT,EXT=EXT,K=K,SW=SW0,etfc=.001,e2c=(.0005,.0015),mode=0,band=.1,s0=S0,s1=S1,r632=True,hmin=0):
    """tool: 'm' 只用微台；'2' 只用正2（最多 2 倍）；'h' 微台整數口＋正2補零頭。放空不足 1 口時用 00632R（反1，全額）。"""
    eq=cap; out=[]; pos=None; ps=None; etf=False; pc=None; sw=0.; lv=[]
    for j in range(s0,s1):
        if pos:
            eq+=pos['q']*mult*(O[j]-C[j-1])
            if pos['e2']>0:
                g=(o2[j]/c2[j-1] if not np.isnan(o2[j]*c2[j-1]) else 1+2*(O[j]/C[j-1]-1)); eq+=pos['e2']*(g-1); pos['e2']*=g
        if ps: eq-=ps['q']*mult*(O[j]-C[j-1]) if ps['q'] else ps['x']*(O[j]/C[j-1]-1); 
        if ps and not ps['q']: ps['x']*=1-(O[j]/C[j-1]-1)
        lv0=lambda a:min(lmax,risk/(2*a/O[j]))
        a1=A[j-1]
        def setpos(L_,kk):   # 目標槓桿 → (口數, 正2 金額)
            if tool=='m': return np.floor(eq*L_*kk/(O[j]*mult)),0.
            if tool=='2': return 0.,eq*min(2.,L_)*kk/2
            q=np.floor(eq*L_*kk/(O[j]*mult)); rest=eq*L_*kk-q*O[j]*mult
            room=eq*.9-q*O[j]*mult*.12   # 留保證金（約契約值 12%）
            return q,max(0.,min(rest/2,room))
        if pos and EXT[j]:
            eq-=pos['q']*2*mult+pos['e2']*e2c[1]; pos=None
            q=np.floor(eq*lv0(a1)/(O[j]*mult)); ps={'q':q,'x':0.,'t':j+2}; 
            if q: eq-=q*2*mult
            elif r632: ps['x']=eq; eq-=eq*.0005
            else: ps=None
        elif pos and pos['act']:
            kk=1. if (pos['top'] or pos['act']==1) else pos['k']
            if pos['act']==1: pos['top']=True
            base=pos['eq0'] if pos['act']==1 and mode==0 else eq
            q,e2=setpos(pos['L'],kk)
            if pos['act']==1 and mode==0 and tool=='m': q=np.floor(pos['eq0']*pos['L']/(pos['e']*mult))
            q=max(q,pos['q']) if tool=='m' else q
            eq-=abs(q-pos['q'])*2*mult+abs(e2-pos['e2'])*(e2c[0] if e2>pos['e2'] else e2c[1]); pos['q'],pos['e2']=q,e2
        if pos: pos['act']=0
        if ps and (j>=ps['t'] or (ENT[j] and not pos and j>ps['t']-2 and K[j]>0)):
            eq-=ps['q']*2*mult if ps['q'] else ps['x']*.0015; ps=None
        new=not pos and ENT[j] and not ps and K[j]>0 and not EXT[j]
        w=SW[j-1] if (not pos and not ps and not new and has[j-1]) else 0.
        if etf:
            oo=eo[j] if has[j] and not np.isnan(eo[j]) else (ec[j] if has[j] else pc); eq*=1+sw*(oo/pc-1); pc=oo
            if w<=0: eq*=1-etfc*sw; etf=False
            elif abs(w-sw)>.2*sw: eq*=1-etfc*abs(w-sw); sw=w
        elif w>0 and has[j] and not np.isnan(eo[j]): etf=True; pc=eo[j]; sw=w; eq*=1-etfc*sw
        if new:
            L_=lv0(a1); q,e2=setpos(L_,K[j])
            if q or e2:
                pos=dict(q=q,e2=e2,e=O[j],a=a1,st=O[j]-2*a1,hi=O[j],k=K[j],L=L_,eq0=eq,top=False,act=0); eq-=q*2*mult+e2*e2c[0]
                lv.append((q*O[j]*mult+2*e2)/eq/K[j]/L_)
        if pos:
            if L[j]<=pos['st']:
                px=min(pos['st'],O[j]); eq+=pos['q']*mult*(px-O[j])+pos['e2']*2*(px/O[j]-1); eq-=pos['q']*2*mult+pos['e2']*e2c[1]; pos=None
            else:
                eq+=pos['q']*mult*(C[j]-O[j])
                if pos['e2']>0:
                    g=c2[j]/o2[j] if not np.isnan(c2[j]*o2[j]) else 1+2*(C[j]/O[j]-1); eq+=pos['e2']*(g-1); pos['e2']*=g
                pos['hi']=max(pos['hi'],H[j]); pos['st']=max(pos['st'],pos['hi']-3*A[j])
                if not(j+1<n and EXT[j+1]):
                    if pos['k']<1 and not pos['top'] and pos['st']>=pos['e'] and C[j]-pos['e']>=2*pos['a']: pos['act']=1
                    elif mode:
                        le=(pos['q']*mult*C[j]+2*pos['e2'])/eq; kk=1. if pos['top'] else pos['k']; Lt=min(pos['L'],2. if tool=='2' else 9)*kk
                        if le<Lt*(1-band) and C[j]>pos['e']: pos['act']=2
        if ps:
            if ps['q']: eq-=ps['q']*mult*(C[j]-O[j])
            else: eq-=ps['x']*(C[j]/O[j]-1)
        if etf and has[j]: eq*=1+sw*(ec[j]/pc-1); pc=ec[j]
        out.append(max(eq,1.)/cap)
    return np.array(out),np.array(lv)
if __name__=='__main__':
    print('檢查和引擎相同',np.max(np.abs(sim2('m')[0]/run()-1)))
    m=10*36915/10700
    for lab,mm,cap in(('當年指數（1口約10.7萬）40萬',10,4e5),('今天級距（1口約36.9萬）40萬',m,4e5),('今天級距 60萬',m,6e5),('今天級距 100萬',m,1e6)):
        print('==',lab)
        for tool,nm in(('m','只用微台'),('2','只用正2'),('h','微台＋正2補零頭')):
            for md in(0,1):
                v,lv=sim2(tool,cap=cap,mult=mm,mode=md); line(f"{nm}{' ＋補槓桿10%' if md else ''}",v)
                if not md: print('     進場時實際槓桿÷目標：平均',lv.mean().round(2),'前 15 筆',lv[:15].round(2))
