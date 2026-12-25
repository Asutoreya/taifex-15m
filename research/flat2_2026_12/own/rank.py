"""空手日總排名：每種做法只算完全空手的日子，換算成同樣波動（空手日年化 10%）來比：報酬、夏普、回檔、前後兩段、拿掉最好 5 天。商品類扣每段進出一次的成本。"""
import warnings; warnings.filterwarnings('ignore')
import sys,io,contextlib; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/w')
with contextlib.redirect_stdout(io.StringIO()):
    from final import *; import hedge1 as h1; from n50 import night as _n
sd=st.set_index('date'); fl=(sd.state=='flat')&(sd.busy==0); FD=list(sd.index[fl]); X=pd.to_datetime(FD); alld=list(sd.index); pos={d:i for i,d in enumerate(alld)}
first=np.array([pos[d]==0 or not fl.iloc[pos[d]-1] for d in FD]); last=np.array([pos[d]==len(alld)-1 or not fl.iloc[pos[d]+1] for d in FD]); new=np.array([d>='2018-08-09' for d in FD]); yrs=11.53
W=h1.W; L=h1.L
def px(f,live=None): return h1.rd(f,live)
def us(c):   # 台灣日期 d 的空手日：拿 d 當天的美股收盤報酬（d 日盤後到隔天清晨）
    r=c.pct_change(); return r.reindex(X).fillna(0).values
def tw(c): return c.pct_change().reindex(X).fillna(0).values
C=lambda y,c: y-(first|last)*c      # 每段進、出各扣一次
txd=pd.read_csv(S+'rb/data/tx_1d.csv') if False else None
rows=[]
def add(nm,y,y2=None): rows.append((nm,np.asarray(y,float)))
# 短單：損益記在交易日；夜盤單記在隔天（隔天不是空手日也算進來）
def trade(parts):
    y=np.zeros(ND)
    for (r,x),risk in parts: np.add.at(y,r,(risk(r) if callable(risk) else risk)*x)
    return y
FI=np.array([DIX[d] for d in FD]); g=tr('g',mask=FLAT); n=tr('n'); rv=tr('r',mask=FLAT,th=.5,ex=74); T3=tier(.03,.015)
def tadd(nm,parts):
    y=trade(parts); m=np.zeros(ND,bool); m[FI]=True; m|=(y!=0); rows.append((nm,y[m],np.array([d>='2018-08-09' for d in np.array(DATES)[m]])))
tadd('早盤跳空單',[(g,.02)]); tadd('夜盤美股開盤單',[(n,.02)]); tadd('兩招一起（現在的規則）',[(g,.02),(n,.02)]); tadd('兩招一起、停損上限看波動',[(g,T3),(n,T3)]); tadd('兩招一起、只有早盤單看波動',[(g,T3),(n,.02)]); tadd('早盤逆勢單（新，未證實）',[(rv,.02)])
hd=h1.sleeve()['2015':].sum(axis=1).reindex(X).fillna(0).values; add('避險三腳（各自 100 日線上才抱）',hd)
tx=pd.read_csv(L+'twii_1d.csv',parse_dates=['time']).set_index('time').close
add('抱台指（近月，隔夜＋日盤）',C(np.r_[[dC[DIX[d],298]/dC[DIX[d]-1,298]-1 for d in FD]],1.25e-4))
add('放空台指',C(-np.r_[[dC[DIX[d],298]/dC[DIX[d]-1,298]-1 for d in FD]],1.25e-4))
add('只抱隔夜（每天進出）',np.r_[[day_o[DIX[d]]/dC[DIX[d]-1,298]-1 for d in FD]]-2.5e-4)
for nm,f,lv,c in (('黃金','yahoo_us/y_us_gld.csv','gld_1d.csv',3e-4),('標普 500','yahoo_us/y_us_spx.csv','spx_1d.csv',2e-4),('那斯達克','yahoo_us/y_us_ixic.csv',None,2e-4),('費半','yahoo_us/y_us_sox.csv','sox_1d.csv',5e-4),('美國長天期公債 TLT','yahoo_us/y_us_tlt.csv',None,5e-4),
    ('原油','yahoo_us/y_cm_oil.csv',None,5e-4),('銅','yahoo_us/y_cm_copper.csv',None,5e-4),('日經','yahoo_us/y_as_n225.csv',None,3e-4),('韓股','yahoo_us/y_as_ks11.csv',None,3e-4),('恆生','yahoo_us/y_as_hsi.csv',None,3e-4),('美元指數','yahoo_us/y_fx_dxy.csv','dxy_1d.csv',2e-4),('美元兌台幣','yahoo_us/y_fx_twd.csv',None,3e-4)):
    try: add('抱'+nm,C(us(px(f,lv)),c))
    except Exception as e: print(nm,repr(e)[:80])
def desc(y,nw):
    s=y.std(); k=.10/(s*245**.5); z=k*y; e=np.cumsum(z); dd=(e-np.maximum.accumulate(np.r_[0,e])[1:]).min(); sh=lambda q:q.mean()/q.std()*245**.5 if len(q)>5 and q.std()>0 else np.nan
    b=np.sort(z)[::-1][:5].sum(); return dict(每年=z.sum()/yrs*100,夏普=sh(y),回檔=dd*100,報酬回檔比=z.sum()/yrs/-dd,前段夏普=sh(y[~nw]),後段夏普=sh(y[nw]),拿掉最好5天每年=(z.sum()-b)/yrs*100,最差一天=z.min()*100)
D=pd.DataFrame({r[0]:desc(r[1],r[2] if len(r)>2 else new) for r in rows}).T.sort_values('夏普',ascending=False); pd.set_option('display.width',240); pd.set_option('display.unicode.east_asian_width',True); print('空手日',len(FD),'天、',first.sum(),'段；全部換算成空手日年化波動 10%'); print(D.round(2).to_string())
