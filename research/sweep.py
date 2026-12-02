import sys; sys.path.insert(0,'/home/hatch/workspace/makefun/stocks-race-24h-20261202-0400/research')
from sim4 import sim
base=dict(fast=12,slow=26,donch_n=20,mom_bars=10,mom_bps=25,veto_bars=60,veto_bps=-50,trail_bps=100,target=500)
def show(name, p, **kw):
    r=sim(p); h1=sim(p,0,720); h2=sim(p,720,1440)
    print(f"{name:34s} full {r['pnl']:+7.2f} tr{r['trades']:3d} dd{r['maxdd']:5.2f} | h1 {h1['pnl']:+7.2f} h2 {h2['pnl']:+7.2f}")
show('base', base)
for t in [40,50,60,80,150,200]:
    show(f'trail {t}', dict(base, trail_bps=t))
for m in [15,35,50]:
    show(f'mom {m}', dict(base, mom_bps=m))
for v in [-20,-100]:
    show(f'veto {v}', dict(base, veto_bps=v))
for tg in [250,400]:
    show(f'target {tg}', dict(base, target=tg))
for f,s in [(8,32),(12,26),(21,55)]:
    show(f'ema {f}/{s}', dict(base, fast=f, slow=s))
for dn in [10,30]:
    show(f'donch {dn}', dict(base, donch_n=dn))
