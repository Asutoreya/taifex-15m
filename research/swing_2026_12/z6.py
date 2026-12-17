from page_data import *
for l in (4,5,6,7):
    Q,t2,_=rules(end='2026-12-17',ZT=zc(fr,l,60),ZO=zc(orr,l,60)); line(f'z 用 {l} 天',account(Q,t2,mult=M))
