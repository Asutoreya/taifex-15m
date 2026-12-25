"""規格說『標普、那指、羅素 2005～2020（台股季線下）同向 +0.10～+0.14』。可是抱 0050 的晚上是台股在季線上 → 兩邊都看。"""
import sys; sys.path.insert(0,'/tmp/claude-0/s/639170154110/scratchpad/ver/s3')
from fxa import *
n1=lambda z,w:(z['gc'] if w==0 else z['go'])==1
for tab in('clk','own'):
    print('\n===','和台指一樣的時鐘' if tab=='clk' else '自己的收盤→美股開盤→隔天自己開盤')
    for lab,g in(('台股季線上、隔天就開盤',lambda z,w:z['tw']&n1(z,w)),('台股季線下、隔天就開盤',lambda z,w:~z['tw']&n1(z,w)),('台股季線上（含週五）',lambda z,w:z['tw']),('台股季線下（含週五）',lambda z,w:~z['tw'])):
        print('--',lab)
        if tab=='clk':
            for k in US: line(k,get([k],tab,f=g))
        line('美股 3 個',get(US,tab,f=g)); line('亞洲 2 個',get(AS,tab,f=g))
        if tab=='own': line('歐洲 3 個',get(EU,tab,f=g))
        line('8 個全部',get(IX,tab,f=g))
print('\n=== 前後段（和台指一樣的時鐘、美股 3 個、隔天就開盤）')
for a,b in((2005,2009),(2010,2014),(2015,2020)):
    line(f'{a}～{b}',get(US,'clk',f=lambda z,w:n1(z,w)&(z['yr']>=a)&(z['yr']<=b))); line(f'  其中台股季線上',get(US,'clk',f=lambda z,w:n1(z,w)&z['tw']&(z['yr']>=a)&(z['yr']<=b)))
