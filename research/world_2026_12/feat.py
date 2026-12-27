"""每個月底「當時已經知道」的特徵，方向統一成「越大越看好」的直覺版本。總經資料往後延：領先指標延 2 個月、CPI／長債／EPU／GPR 延 1 個月，政策利率、匯率、價格不延。"""
from panel import *


def feats(P):
    R = P["ret"]; idx = R.index; cs = R.columns
    lg = np.log1p(R); F = {}
    # 只用連續 L 個月都有報酬的國家
    mom = lambda L, s=0: np.expm1(lg.rolling(L, min_periods=L).sum().shift(s))
    for L in (1, 3, 6, 9, 12):
        F[f"動能{L}月"] = mom(L)
    F["動能12-1月"] = mom(11, 1)
    F["動能3/6/12平均"] = (F["動能3月"].rank(axis=1, pct=True) + F["動能6月"].rank(axis=1, pct=True) + F["動能12月"].rank(axis=1, pct=True)) / 3
    v = R.rolling(12, min_periods=12).std() * 12 ** .5
    F["動能12月÷波動"] = F["動能12月"] / v
    lv = np.exp(lg.fillna(0).cumsum()).where(R.notna())
    F["離10月線"] = lv / lv.rolling(10, min_periods=10).mean() - 1
    F["離12月高點"] = lv / lv.rolling(12, min_periods=12).max() - 1
    rel = lv.div(lv.mean(axis=1), axis=0)
    F["低波動"] = -v
    # 便宜程度
    F["殖利率"] = P["dy"].reindex(idx)
    F["殖利率比自己5年平均"] = (P["dy"] - P["dy"].rolling(60, min_periods=36).mean()).reindex(idx)
    F["5年反轉"] = -mom(48, 12)
    F["匯率便宜(實質匯率比10年平均)"] = -(np.log(P["reer"]) - np.log(P["reer"].rolling(120, min_periods=60).mean())).shift(1).reindex(idx)
    # 利率
    pol = P["pol"].reindex(idx).ffill(limit=2)
    F["政策利率6月下降"] = -(pol - pol.shift(6)); F["政策利率12月下降"] = -(pol - pol.shift(12))
    F["利率比美國低"] = -(pol.sub(pol["US"], axis=0))
    cpi = P["cpi"].shift(1).reindex(idx).ffill(limit=3)
    F["實質利率低"] = -(pol - cpi); F["通膨6月下降"] = -(cpi - cpi.shift(6))
    lt = P["lt"].shift(1).reindex(idx).ffill(limit=2); st = P["st"].shift(1).reindex(idx).ffill(limit=2)
    F["長債利率6月下降"] = -(lt - lt.shift(6)); F["殖利率曲線陡"] = lt - st
    # 景氣（OECD，會事後修正，這裡用現在的版本 → 結果偏樂觀）
    for k, n in (("cli", "領先指標"), ("bci", "企業信心"), ("cci", "消費信心")):
        x = P[k].shift(2).reindex(idx).ffill(limit=2)
        F[f"{n}6月上升"] = x - x.shift(6); F[f"{n}3月上升"] = x - x.shift(3)
    # 匯率動能
    n = np.log(P["neer"]).reindex(idx)
    F["匯率3月升值"] = n - n.shift(3); F["匯率12月升值"] = n - n.shift(12)
    # 政策與地緣風險（都是數新聞算出來的）
    e = np.log(P["epu"].clip(lower=1)).shift(1).reindex(idx); g = np.log(P["gpr"].clip(lower=.005)).shift(1).reindex(idx)
    z = lambda x, w=36: (x - x.rolling(w, min_periods=24).mean()) / x.rolling(w, min_periods=24).std()
    F["政策不確定低(比自己3年)"] = -z(e); F["政策不確定3月下降"] = -(e.rolling(3).mean() - e.shift(3).rolling(3).mean())
    F["地緣風險低(比自己3年)"] = -z(g); F["地緣風險3月下降"] = -(g.rolling(3).mean() - g.shift(3).rolling(3).mean())
    return {k: x.reindex(index=idx, columns=cs) for k, x in F.items()}


def fwd(R, h):
    lg = np.log1p(R); x = lg.rolling(h, min_periods=h).sum().shift(-h)
    return np.expm1(x)
