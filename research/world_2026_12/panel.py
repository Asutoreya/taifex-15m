"""把抓到的原始檔整理成月資料（和 ETF 日資料），存 SP/panel.pkl。全部以「當月底就知道」為準：總經資料往後延，避免偷看未來。"""
from lib import *
import zipfile, pickle
RAW = SP + "/raw/"
# 代號: (MSCI 名稱, 美國掛牌 ETF, BIS 利率區, OECD, EPU 欄, GPR, GDELT FIPS, 中文)
C = {
 "US": ("USA", "SPY", "US", "USA", "US", "USA", "US", "美國"), "CA": ("Canada", "EWC", "CA", "CAN", "Canada", "CAN", "CA", "加拿大"),
 "AU": ("Australia", "EWA", "AU", "AUS", "Australia", "AUS", "AS", "澳洲"), "AT": ("Austria", "EWO", "XM", "AUT", None, None, "AU", "奧地利"),
 "BE": ("Belgium", "EWK", "XM", "BEL", None, "BEL", "BE", "比利時"), "DK": ("Denmark", "EDEN", "DK", "DNK", None, "DNK", "DA", "丹麥"),
 "FI": ("Finland", "EFNL", "XM", "FIN", None, "FIN", "FI", "芬蘭"), "FR": ("France", "EWQ", "XM", "FRA", "France", "FRA", "FR", "法國"),
 "DE": ("Germany", "EWG", "XM", "DEU", "Germany", "DEU", "GM", "德國"), "HK": ("HongKong", "EWH", "HK", None, None, "HKG", "HK", "香港"),
 "IE": ("Ireland", "EIRL", "XM", "IRL", "Ireland", None, "EI", "愛爾蘭"), "IT": ("Italy", "EWI", "XM", "ITA", "Italy", "ITA", "IT", "義大利"),
 "JP": ("Japan", "EWJ", "JP", "JPN", "Japan", "JPN", "JA", "日本"), "NL": ("Netherlands", "EWN", "XM", "NLD", None, "NLD", "NL", "荷蘭"),
 "NZ": ("NewZealand", "ENZL", "NZ", "NZL", None, None, "NZ", "紐西蘭"), "NO": ("Norway", "NORW", "NO", "NOR", None, "NOR", "NO", "挪威"),
 "PT": ("Portugal", None, "XM", "PRT", None, "PRT", "PO", "葡萄牙"), "SG": ("Singapore", "EWS", None, None, "Singapore", None, "SN", "新加坡"),
 "ES": ("Spain", "EWP", "XM", "ESP", "Spain", "ESP", "SP", "西班牙"), "SE": ("Sweden", "EWD", "SE", "SWE", None, "SWE", "SW", "瑞典"),
 "CH": ("Switzerland", "EWL", "CH", "CHE", None, "CHE", "SZ", "瑞士"), "GB": ("UK", "EWU", "GB", "GBR", "UK", "GBR", "UK", "英國"),
 "IL": ("Israel", "EIS", "IL", "ISR", None, "ISR", "IS", "以色列"), "AR": ("Argentina", "ARGT", "AR", None, None, "ARG", "AR", "阿根廷"),
 "BR": ("Brazil", "EWZ", "BR", "BRA", "Brazil", "BRA", "BR", "巴西"), "CL": ("Chile", "ECH", "CL", "CHL", "Chile", "CHL", "CI", "智利"),
 "CN": ("China", "FXI", "CN", "CHN", "China", "CHN", "CH", "中國"), "CO": ("Colombia", "GXG", "CO", "COL", None, "COL", "CO", "哥倫比亞"),
 "CZ": ("Czech", None, "CZ", "CZE", None, None, "EZ", "捷克"), "EG": ("Egypt", None, None, None, None, "EGY", "EG", "埃及"),
 "GR": ("Greece", "GREK", "XM", "GRC", "Greece", None, "GR", "希臘"), "HU": ("Hungary", None, "HU", "HUN", None, "HUN", "HU", "匈牙利"),
 "IN": ("India", "EPI", "IN", "IND", "India", "IND", "IN", "印度"), "ID": ("Indonesia", "EIDO", "ID", "IDN", None, "IDN", "ID", "印尼"),
 "KR": ("Korea", "EWY", "KR", "KOR", "Korea", "KOR", "KS", "韓國"), "MY": ("Malaysia", "EWM", "MY", None, None, "MYS", "MY", "馬來西亞"),
 "MX": ("Mexico", "EWW", "MX", "MEX", "Mexico", "MEX", "MX", "墨西哥"), "PE": ("Peru", "EPU", "PE", None, None, "PER", "PE", "秘魯"),
 "PH": ("Philippines", "EPHE", "PH", None, None, "PHL", "RP", "菲律賓"), "PL": ("Poland", "EPOL", "PL", "POL", None, "POL", "PL", "波蘭"),
 "ZA": ("SouthAfrica", "EZA", "ZA", "ZAF", None, "ZAF", "SF", "南非"), "TW": ("Taiwan", "EWT", None, None, None, "TWN", "TW", "台灣"),
 "TH": ("Thailand", "THD", "TH", None, None, "THA", "TH", "泰國"), "TR": ("Turkey", "TUR", "TR", "TUR", None, "TUR", "TU", "土耳其"),
 "VN": ("Vietnam", "VNM", None, None, None, "VNM", "VM", "越南")}
NAME = {k: v[7] for k, v in C.items()}
DM = "US CA AU AT BE DK FI FR DE HK IE IT JP NL NZ NO PT SG ES SE CH GB IL".split()
BUY = "US JP KR CN HK IN DE GB FR VN TW".split()        # 台灣人比較買得到的（之後再細分工具）


def bis(name, sel, freq="M"):
    z = zipfile.ZipFile(RAW + f"bis/{name}.zip"); d = pd.read_csv(z.open(z.namelist()[0]), low_memory=False)
    d = d[(d["FREQ"] == freq)]
    for k, v in sel.items():
        d = d[d[k] == v]
    t = [c for c in d.columns if len(c) == (7 if freq == "M" else 10) and c[:2] in ("19", "20") and "Q" not in c]
    x = d.set_index("REF_AREA")[t].T.apply(pd.to_numeric, errors="coerce"); x.index = pd.to_datetime(x.index) + pd.offsets.MonthEnd(0)
    return x.loc["1990":]


def oecd(f, meas, **kw):
    d = pd.read_csv(RAW + f"oecd/{f}.csv", low_memory=False); d = d[d["MEASURE"] == meas]
    for k, v in kw.items():
        d = d[d[k] == v]
    x = d.pivot_table(index="TIME_PERIOD", columns="REF_AREA", values="OBS_VALUE", aggfunc="last"); x.index = pd.to_datetime(x.index) + pd.offsets.MonthEnd(0)
    return x


def build():
    P = {}
    px, tr = {}, {}
    for k, v in C.items():
        for var, o in (("STRD", px), ("GRTR", tr)):
            f = RAW + f"msci/{v[0]}_{var}.csv"
            if os.path.exists(f):
                d = pd.read_csv(f); s = pd.Series(d["level"].values, index=pd.to_datetime(d["date"].astype(str))).sort_index()
                o[k] = s.resample("ME").last()
    P["px"], P["tr"] = pd.DataFrame(px), pd.DataFrame(tr)
    for w in ("World", "ACWI", "EM", "EAFE"):
        d = pd.read_csv(RAW + f"msci/{w}_STRD.csv"); P["w_" + w] = pd.Series(d["level"].values, index=pd.to_datetime(d["date"].astype(str))).sort_index().resample("ME").last()
    P["px"], P["tr"] = P["px"].dropna(axis=1, how="all"), P["tr"].dropna(axis=1, how="all")
    # 月報酬：有含息用含息，沒有用價格（1997～2000）
    rp, rt = P["px"].pct_change(fill_method=None), P["tr"].pct_change(fill_method=None)
    P["ret"] = rt.combine_first(rp)
    # MSCI 這個介面沒有的國家：美國掛牌 ETF（含息）優先，更早的用當地指數換美元（價格）
    z = zipfile.ZipFile(RAW + "bis/WS_XRU.zip"); x = pd.read_csv(z.open(z.namelist()[0]), low_memory=False); x = x[(x["FREQ"] == "M") & (x["COLLECTION"] == "E")]
    t = [c for c in x.columns if len(c) == 7 and c[:2] in ("19", "20") and "Q" not in c]; x = x.drop_duplicates("REF_AREA").set_index("REF_AREA")[t].T.apply(pd.to_numeric, errors="coerce")
    x.index = pd.to_datetime(x.index) + pd.offsets.MonthEnd(0); P["xru"] = x.loc["1980":]
    LOC = {"SG": "STI", "MY": "KLSE", "ID": "JKSE", "TH": "SET_BK", "PH": "PSEI_PS", "IL": "TA35_TA", "MX": "MXX"}
    for k in ("SG", "MY", "MX", "ID", "TH", "PH", "IL", "VN"):
        r = clean(rd(RAW + f"etf/{C[k][1]}.csv", "adj")).resample("ME").last().loc[:"2026-11-30"].pct_change(fill_method=None)
        if k in LOC and os.path.exists(RAW + f"idx/{LOC[k]}.csv"):
            l = clean(rd(RAW + f"idx/{LOC[k]}.csv", "close")).resample("ME").last(); r = r.combine_first((l / P["xru"][k].reindex(l.index)).pct_change(fill_method=None))
        P["ret"][k] = r.reindex(P["ret"].index)
    P["dy"] = ((1 + rt).rolling(12).apply(np.prod, raw=True) / (1 + rp).rolling(12).apply(np.prod, raw=True) - 1).where(rt.notna())      # 近 12 個月殖利率（近似）
    pr = bis("WS_CBPOL", {}); P["pol"] = pd.DataFrame({k: pr[v[2]] for k, v in C.items() if v[2] in pr})
    for k in ("DE", "FR", "IT", "ES", "NL", "BE", "AT", "FI", "IE", "PT", "GR"):      # 歐元以前用各國自己的利率
        b = C[k][2] and {"GR": "GR"}.get(k, k)
        if b in pr: P["pol"][k] = P["pol"].get(k, pd.Series(dtype=float)).combine_first(pr[b])
    re_ = bis("WS_EER", {"EER_TYPE": "R", "EER_BASKET": "B"}); ne = bis("WS_EER", {"EER_TYPE": "N", "EER_BASKET": "B"})
    m = lambda x: pd.DataFrame({k: x[k if k in x else "XM"] for k in C if k in x})
    P["reer"], P["neer"] = m(re_), m(ne)
    cp = bis("WS_LONG_CPI", {"UNIT_MEASURE": 771}); P["cpi"] = m(cp)
    ro = lambda x: pd.DataFrame({k: x[v[3]] for k, v in C.items() if v[3] in x})
    P["cli"] = ro(oecd("cli", "LI", ADJUSTMENT="AA")); P["bci"] = ro(oecd("cli", "BCICP")); P["cci"] = ro(oecd("cli", "CCICP"))
    P["lt"] = ro(oecd("finmark", "IRLT")); P["st"] = ro(oecd("finmark", "IR3TIB"))
    e = pd.read_excel(RAW + "epu/epu_all.xlsx"); e = e[pd.to_numeric(e["Month"], errors="coerce").notna() & pd.to_numeric(e["Year"], errors="coerce").notna()]
    e.index = pd.to_datetime(dict(year=e["Year"].astype(int), month=e["Month"].astype(int), day=1)) + pd.offsets.MonthEnd(0)
    P["epu"] = pd.DataFrame({k: pd.to_numeric(e[v[4]], errors="coerce") for k, v in C.items() if v[4]}).loc["1990":]
    g = pd.read_csv(W + "gpr/gpr_monthly.csv"); g.index = pd.to_datetime(g["month"]) + pd.offsets.MonthEnd(0)
    P["gpr"] = pd.DataFrame({k: g["GPRC_" + v[5]] for k, v in C.items() if v[5]}).loc["1985":]; P["gpr_us"] = g["GPR"].loc["1985":]
    # 美國掛牌 ETF（美元、含息、日資料）
    E = {}
    for f in glob.glob(RAW + "etf/*.csv"):
        n = os.path.basename(f)[:-4]
        if n.endswith("_div"): continue
        E[n] = clean(rd(f, "adj"))
    P["etf"] = pd.DataFrame(E).sort_index()
    X = {}
    for f in glob.glob(RAW + "fx/*_X.csv"):
        n = os.path.basename(f)[:-6]; s = clean(rd(f, "close"), .2); X[n] = s
    P["fx"] = pd.DataFrame(X).sort_index()
    pickle.dump(P, open(SP + "/panel.pkl", "wb"))
    return P


if __name__ == "__main__":
    P = build()
    for k, v in P.items():
        if isinstance(v, pd.DataFrame) and len(v.dropna(how="all")): print(k, v.shape, str(v.dropna(how="all").index[0])[:10], str(v.dropna(how="all").index[-1])[:10], "最後一列有值", int(v.dropna(how="all").iloc[-1].notna().sum()))
