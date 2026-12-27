"""各國股市強弱研究：共用。資料夾 WD（預設 scratchpad/w，環境變數可改）：每個市場一個 CSV。"""
import csv, os, glob
import numpy as np, pandas as pd
SP = os.environ.get("SP", "/tmp/claude-0/s/928989875439/scratchpad")
W = SP + "/w/"


def rd(path, col="adjclose"):
    d = pd.read_csv(path)
    d.columns = [c.lower() for c in d.columns]
    c = col if col in d.columns else ("adj" if "adj" in d.columns else "close")
    s = pd.Series(pd.to_numeric(d[c], errors="coerce").values, index=pd.to_datetime(d["date"])).dropna()
    s = s[~s.index.duplicated(keep="last")].sort_index()
    return s[s > 0]


def clean(s, lim=.45):
    """拿掉單日假跳動：當天和隔天來回超過 lim 的點。"""
    r = s.pct_change()
    bad = (r.abs() > lim) & (r.shift(-1).abs() > lim * .6) & (np.sign(r) != np.sign(r.shift(-1)))
    return s[~bad]


def month_end(s, last=None):
    m = s.resample("ME").last()
    if last is not None:
        m = m[m.index <= last]
    return m


def nw_t(x, L=None):
    """平均數的 t 值（Newey–West）。"""
    x = np.asarray(x, float); x = x[~np.isnan(x)]; n = len(x)
    if n < 12:
        return np.nan
    L = L if L is not None else int(4 * (n / 100) ** (2 / 9)) + 1
    e = x - x.mean(); v = e @ e / n
    for k in range(1, L + 1):
        v += 2 * (1 - k / (L + 1)) * (e[k:] @ e[:-k]) / n
    return x.mean() / np.sqrt(v / n) if v > 0 else np.nan


def stats(r, f=12):
    r = pd.Series(r).dropna()
    if len(r) < 6:
        return dict(n=len(r), cagr=np.nan, vol=np.nan, sh=np.nan, dd=np.nan)
    e = (1 + r).cumprod()
    return dict(n=len(r), cagr=(e.iloc[-1] ** (f / len(r)) - 1) * 100, vol=r.std() * f ** .5 * 100, sh=r.mean() / r.std() * f ** .5,
                dd=((e / np.maximum(1, e.cummax())) - 1).min() * 100)


def line(lab, r, f=12):
    s = stats(r, f)
    print(f"{lab:38s} n={s['n']:4d} 年化 {s['cagr']:6.1f}% 波動 {s['vol']:5.1f}% 夏普 {s['sh']:5.2f} 最大回檔 {s['dd']:6.1f}%")
    return s


def rank_ic(sig, fwd, minn=5):
    """每個月：訊號和之後報酬的等級相關。sig、fwd：月 × 國家。"""
    out = {}
    for d in sig.index:
        if d not in fwd.index:
            continue
        a, b = sig.loc[d], fwd.loc[d]
        ok = a.notna() & b.notna()
        if ok.sum() < minn:
            continue
        x, y = a[ok].rank(), b[ok].rank()
        if x.std() == 0 or y.std() == 0:
            continue
        out[d] = np.corrcoef(x, y)[0, 1]
    return pd.Series(out)
