"""美國散戶訊號（z ≤ −1.5）買費半：早買或晚買差多少。M＝規則的進場（公布那個週五之後第一個美股開盤）。
提早的版本用了當時還沒公布的資料，只用來看「如果拿得到更早的資料，最多值多少」。執行：python regime/retail_delay.py"""
import sys, os, csv, bisect
sys.path.insert(0, '/home/claude/taifex-15m/tools')
import signals as S, foreign, swing
D = '/home/claude/taifex-15m/data'; HERE = os.path.dirname(os.path.abspath(__file__))
rows = {}
for p in (HERE + '/../_cache/yahoo_us/y_us_sox.csv', D + '/hist/sox_1d.csv', D + '/sox_1d.csv'):
    for r in csv.DictReader(open(p, encoding='utf-8')):
        d = r.get('time') or r.get('date')
        try: rows[d[:10]] = [float(r[k]) for k in ('open', 'high', 'low', 'close')]
        except (ValueError, TypeError, KeyError): pass
sox = swing.add_atr([dict(d=d, o=v[0], h=v[1], l=v[2], c=v[3]) for d, v in sorted(rows.items())]); ds = [b['d'] for b in sox]
net, seen = S.load_cftc(D + '/cftc_nq.csv'), S.load_seen(D + '/cftc_nq.csv')
Z = S.retail_z(S.weekly_cftc(net, seen)); ZT = foreign.z_all(D + '/foreign.csv')
sig = [d for d, z in Z.items() if z <= -1.5]
mean = lambda x: sum(x) / len(x); med = lambda x: sorted(x)[len(x) // 2]
print('資料', ds[0], ds[-1], '訊號', len(sig), sig[0], sig[-1])
ev = [bisect.bisect_right(ds, S.release(d)) for d in sig]; ev = [j for j in ev if j < len(ds) - 5]
def t(x): m = mean(x); s = (sum((v - m) ** 2 for v in x) / (len(x) - 1)) ** .5; return m / s * len(x) ** .5
for nm, f in (('週五收盤→週一開盤', lambda j: sox[j]['o'] / sox[j-1]['c'] - 1), ('週五開盤→週一開盤', lambda j: sox[j]['o'] / sox[j-1]['o'] - 1), ('週四開盤→週一開盤', lambda j: sox[j]['o'] / sox[j-2]['o'] - 1),
              ('週一開盤→週二開盤', lambda j: sox[j+1]['o'] / sox[j]['o'] - 1), ('週一開盤→5 天後開盤', lambda j: sox[j+5]['o'] / sox[j]['o'] - 1)):
    x = [f(j) * 100 for j in ev]; print(f'{nm} {len(x)} 次 平均 {mean(x):+.2f}% 中位 {med(x):+.2f}% 漲的 {sum(v > 0 for v in x) / len(x) * 100:.0f}% t {t(x):.1f}')
def run(k, a, b, both):
    it = {}
    for d in sig:
        j = bisect.bisect_right(ds, S.release(d)) + k
        if a <= d < b and j < len(ds): it.setdefault(j, []).append(('enter', '散戶', d))
    for d, z in ZT.items():
        if a <= d < b:
            j = bisect.bisect_right(ds, d)
            if z <= -1.5: it.setdefault(j, []).append(('exit', '外資', d))
            if both and z >= 1.5: it.setdefault(j, []).append(('enter', '外資', d))
    T = S.simulate(sox, it, +1, start='2011-01-01')[1]; return [x['pct'] for x in T], T
for nm, a, b in (('2011～2018/6', '2011', '2018-06-01'), ('2018/6～', '2018-06-01', '2027'), ('全部', '2011', '2027')):
    for k in (-2, -1, 0, 1, 2):
        x, T = run(k, a, b, False); print(nm, f'進場 {k:+d} 天：{len(x)} 筆 平均 {mean(x):+.2f}% 賺 {sum(v > 0 for v in x) / len(x) * 100:.0f}% 合計 {sum(x):+.0f}%')
