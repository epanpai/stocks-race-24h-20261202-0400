import sys; sys.path.insert(0,'/home/hatch/workspace/makefun/stocks-race-24h-20261202-0400/research')
from sim4 import sim, DATA, SYMS
import math
base=dict(fast=12,slow=26,donch_n=20,mom_bars=10,mom_bps=25,veto_bars=60,veto_bps=-50,trail_bps=100,target=500)
# per-symbol PnL in each half
for s in SYMS:
    print(s, 'full', sim(base, syms=[s]), 'h1', sim(base,0,720,syms=[s]), 'h2', sim(base,720,1440,syms=[s]))
