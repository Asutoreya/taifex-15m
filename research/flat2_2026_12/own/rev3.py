"""早盤逆勢單的樣本外：(A) 台指 2011～2017/5（還沒有夜盤）：前一晚標普『11:00→16:00 紐約時間』的走勢 → 08:45→10:00 會不會拉回；2017/5～2020/5 同樣算法當對照。
(B) 日經、澳洲：自己的報價在『美股開盤+90 分 → 紐約收盤』的走勢 → 當地現貨開盤後 60～75 分。"""
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/w')
from px import *
import glob
SRC='/home/user/futuresharks/financial-data/pyfinancialdata/data/currencies/oanda/'; f=lambda x:'%4d筆 %+.3f t%4.1f'%(len(x),x.mean(),tstat(x)) if len(x)>4 else '%d筆'%len(x)
def raw(x):
    fs=sorted(glob.glob(SRC+x+'/*/*.csv')); d=pd.concat([pd.read_csv(q,usecols=['time','open','close'],dtype={'open':'float32','close':'float32'}) for q in fs]); t=pd.to_datetime(d.time,utc=True).values.astype('datetime64[m]').astype(np.int64); o=np.argsort(t,kind='stable'); t=t[o]; c=d.close.values[o]; k=np.r_[t[1:]!=t[:-1],True]; return t[k],c[k]
def at(t,c,loc,hm,tz,maxgap=20):
    """當地日期 loc（DatetimeIndex）的 hm 時刻之前最後一筆收盤（最多回看 maxgap 分）"""
    q=(loc+pd.Timedelta(minutes=hm)).tz_localize(tz,ambiguous='NaT',nonexistent='NaT').tz_convert('UTC'); u=q.values.astype('datetime64[m]').astype(np.int64); i=np.searchsorted(t,u,'left')-1; i=np.clip(i,0,len(t)-1); p=c[i].astype(float); p[(u-t[i]>maxgap)|(u<t[0])]=np.nan; return p
def us(sym):
    t,c=raw(sym); d=pd.bdate_range('2005-01-03','2020-05-15'); q={h:at(t,c,d,h,'America/New_York') for h in (570,600,630,660,690,720,960)}; cl=q[960]; hl=pd.Series(abs(cl/lag(cl)-1)).rolling(20).mean().shift(1).values*1.45; return t,c,d,q,hl      # 用平均絕對日報酬 ×1.45 近似 ATR%
if __name__=='__main__':
    t,c,d,q,h=us('SPX500_USD'); L={k:pd.Series((q[960]/q[k]-1)/h,index=d) for k in (570,600,630,660,690,720)}; u=pd.to_datetime(DATES); prev=pd.Series(d,index=d); pos=np.searchsorted(d.values,u.values,'left')-1; Yx={ex:(dC[:,ex]-day_o)/PA for ex in (29,59,74,104)}; okA=np.isfinite(PA)&np.isfinite(day_o)&(pos>0)&(u<=pd.Timestamp('2020-05-18'))
    print('(A) 台指 08:45 逆著前一晚標普後段走勢（毛利，ATR）')
    for k in (570,660,690):
        mv=np.full(ND,np.nan); mv[okA]=L[k].values[pos[okA]]
        for th in (.2,.35,.5):
            for lab,p in (('2011～2017/5 樣本外',np.array([x<'2017-05-16' for x in DATES])),('2017/5～2020/5 對照',np.array([x>='2017-05-16' for x in DATES]))):
                m=okA&p&(abs(mv)>th); s=-np.sign(mv[m]); b=BELOW[m]; print('  紐約%d:%02d→16:00 >%.2f %s'%(k//60,k%60,th,lab),'｜'.join('到08:45+%d %s'%(ex+1,f((s*Yx[ex][m]))) for ex in (29,59,74,104)),'｜季線下 10:00',f((s*Yx[74][m])[b]))
