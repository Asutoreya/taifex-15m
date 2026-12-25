"""整個帳戶：現在的規則（gap10＋night 2%）→ ＋夜盤抱 0050 同向 → gap10 高波動 3%／低 1.5% → 兩個都加；短單優勢全額／對折／歸零；兩段實際回測＋5 年重抽（主規則優勢打 6 折）。"""
import warnings; warnings.filterwarnings('ignore')
import sys,io,contextlib; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/w')
with contextlib.redirect_stdout(io.StringIO()):
    import n50b as nb; from final import *
z=nb.pn(nb.sg(30,.15,0.,1),nb.BB[(30,.75)]); k=np.flatnonzero(np.isfinite(z)&nb.M5); E=(k,z[k]/.75)
G,N=tr('g'),tr('n'); T3=tier(.03,.015); T32=tier(.03,.02)
C=[('不做短單',[]),('現在：早盤＋夜盤 2%',[(G,.02),(N,.02)]),('＋夜盤也做抱0050的晚上（同向）',[(G,.02),(N,.02),(E,.02)]),('早盤 3%/1.5%、夜盤 2%',[(G,T3),(N,.02)]),('早盤 3%/2%、夜盤 2%',[(G,T32),(N,.02)]),('兩個都加',[(G,T3),(N,.02),(E,.02)])]
if __name__=='__main__':
    for lab,p in C:
        o=[]
        for h in (0.,.5): d=day(p,h); o.append('短單優勢%3d%%：標準 新 %s 舊 %s｜1.5倍 新 %s 舊 %s'%(100-100*h,S1((rule+d)[NEWm]),S1((rule+d)[OLDm]),S1((rs+d)[NEWm]),S1((rs+d)[OLDm])))
        d=day(p); print(lab,'｜',S0(d) if p else '單獨 -'); print('   '+'\n   '.join(o if p else o[:1]))
    for nm,base in (('標準',rule),('1.5倍',rs)):
        act=np.abs(base)>0; hb=base-.4*base[act].mean()*act
        for lab,p in C:
            o=[]
            for h in ((0.,.5,1.) if p else (0.,)): q=boot(hb,day(p,h),1.,6000,1225,25,7); o.append('優勢%3d%%：年化中位%5.1f%% 掉35%%機率%5.1f%%'%(100-100*h,(np.median(q[:,0])**.2-1)*100,(q[:,1]<=-.35).mean()*100))
            print(nm,'%-20s'%lab,'｜'.join(o))
