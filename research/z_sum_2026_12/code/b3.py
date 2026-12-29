"""B3：總和只換進場（出場維持單日 z≤−1.5）的 81 組鄰近配對比較＋N=1 對照。"""
from b1 import *
CA=[(1,1.25),(1,1.5)]+[(N,a) for N in(2,3,4,5,6,8,10) for a in(.5,.75,1.,1.25,1.5)]
def one(a):
    seg,p,mode=a; s=Seg(seg); l,w,q,b=p
    if seg=='new': z,zo=s.arr(zz(p)[0]),s.arr(zz(p)[1])
    else: z,zo=s.arr(zold(p)),np.full(s.n,np.nan)
    kw=dict(topup=0.,add=0.) if mode=='raw' else {}; sz=s.szraw if mode=='raw' else s.sz; o=[]
    for N,a_ in CA:
        Sf=np.nan_to_num(zroll(z,N)/N); So=np.nan_to_num(zroll(zo,N)/N,nan=-9.); x=z<=-1.5; o.append(s.run((Sf>=a_)|((So>=a_)&s.up),x,sz=sz,**kw))
    # 縮放過的 z：q（1.25/1.5/1.75）的鄰居＝門檻上下移
    return bline(s,z,zo,mode=='raw'),np.array(o)
if __name__=='__main__':
    for mode in('full','raw'):
        for seg in('new','old'):
            with Pool(4) as P: R_=P.map(one,[(seg,p,mode) for p in NB])
            B=np.array([r[0] for r in R_]); A=np.array([r[1] for r in R_]); print('==',mode,seg,f'現行 81 組中位 {np.median(B[:,0]):.1f}/{np.median(B[:,1]):.2f}/{np.median(B[:,2]):.1f} 最差5%回檔 {np.percentile(B[:,2],5):.0f}')
            for i,(N,a) in enumerate(CA):
                D=A[:,i]-B; print(f'  N={N} 總和≥{a*N:g}: 中位 {np.median(A[:,i,0]):.1f}/{np.median(A[:,i,1]):.2f}/{np.median(A[:,i,2]):.1f} 最差5%回檔{np.percentile(A[:,i,2],5):.0f}｜配對 夏普變好{np.mean(D[:,1]>0):.0%}({np.median(D[:,1]):+.2f}) 年化變好{np.mean(D[:,0]>0):.0%}({np.median(D[:,0]):+.1f}) 前段{np.mean(D[:,4]>0):.0%} 後段{np.mean(D[:,6]>0):.0%}')
