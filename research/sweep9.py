import sys; sys.path.insert(0,'/home/hatch/workspace/makefun/stocks-race-24h-20261202-0400/research')
from sim4 import sim
cfg=dict(fast=12,slow=26,donch_n=60,mom_bars=10,mom_bps=25,veto_bars=60,veto_bps=-50,trail_bps=100,target=500,break_bps=10,mkt_sym='SPYX',mkt_bars=60,mkt_bps=0)
def show(name, p, **kw):
    r=sim(p, **kw); h1=sim(p,0,720, **kw); h2=sim(p,720,1440, **kw)
    print(f"{name:44s} full {r['pnl']:+7.2f} tr{r['trades']:3d} dd{r['maxdd']:5.2f} | h1 {h1['pnl']:+7.2f} h2 {h2['pnl']:+7.2f}")
show('A chosen', cfg)
show('B trail80', dict(cfg, trail_bps=80))
show('C break5', dict(cfg, break_bps=5))
show('D NVDA+TSLA only', cfg, syms=['NVDAX','TSLAX'])
show('E trail80 break5', dict(cfg, trail_bps=80, break_bps=5))
show('F trail90', dict(cfg, trail_bps=90))
show('G NVDA+TSLA trail80', dict(cfg, trail_bps=80), syms=['NVDAX','TSLAX'])
show('H break5 NVDA+TSLA', dict(cfg, break_bps=5), syms=['NVDAX','TSLAX'])
# thirds robustness for the finalists
for name,p,kw in [('A',cfg,{}),('B',dict(cfg,trail_bps=80),{}),('E',dict(cfg,trail_bps=80,break_bps=5),{})]:
    t=[sim(p,a,b,**kw)['pnl'] for a,b in [(0,480),(480,960),(960,1440)]]
    print(f'{name} thirds: {[f"{x:+.2f}" for x in t]}')
