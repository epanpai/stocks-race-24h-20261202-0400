import sys; sys.path.insert(0,'/home/hatch/workspace/makefun/stocks-race-24h-20261202-0400/research')
from sim4 import sim
d60=dict(fast=12,slow=26,donch_n=60,mom_bars=10,mom_bps=25,veto_bars=60,veto_bps=-50,trail_bps=100,target=500,break_bps=10)
def show(name, p):
    r=sim(p); h1=sim(p,0,720); h2=sim(p,720,1440)
    print(f"{name:44s} full {r['pnl']:+7.2f} tr{r['trades']:3d} dd{r['maxdd']:5.2f} | h1 {h1['pnl']:+7.2f} h2 {h2['pnl']:+7.2f}")
show('donch60 break10', d60)
for ms,mb,mt in [('SPYX',60,0),('SPYX',60,10),('SPYX',120,0),('SPYX',120,-20),('QQQX',60,0),('QQQX',120,0),('QQQX',60,10)]:
    show(f'mkt {ms} {mb}b >{mt}', dict(d60, mkt_sym=ms, mkt_bars=mb, mkt_bps=mt))
# also: require the symbol's own ret60 > 0 already tested via veto; try target 500 -> 400 with mkt filter
show('mkt SPYX60>0 target400', dict(d60, mkt_sym='SPYX', mkt_bars=60, mkt_bps=0, target=400))
