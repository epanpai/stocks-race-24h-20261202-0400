import sys; sys.path.insert(0,'/home/hatch/workspace/makefun/stocks-race-24h-20261202-0400/research')
from sim4 import sim
cfg=dict(fast=12,slow=26,donch_n=60,mom_bars=10,mom_bps=25,veto_bars=60,veto_bps=-50,trail_bps=100,target=500,break_bps=10,mkt_sym='SPYX',mkt_bars=60,mkt_bps=0)
def show(name, p):
    r=sim(p); h1=sim(p,0,720); h2=sim(p,720,1440)
    print(f"{name:44s} full {r['pnl']:+7.2f} tr{r['trades']:3d} dd{r['maxdd']:5.2f} | h1 {h1['pnl']:+7.2f} h2 {h2['pnl']:+7.2f}")
show('CHOSEN', cfg)
for k,vals in [('donch_n',[30,40,90]),('break_bps',[5,15]),('mom_bps',[15,20,30,35]),('trail_bps',[80,120]),('target',[400]),('fast',[8,21]),('slow',[21,32]),('veto_bps',[-30,-70])]:
    for v in vals:
        show(f'{k}={v}', dict(cfg, **{k:v}))
# per-symbol with chosen
for s in ['NVDAX','QQQX','SPYX','TSLAX']:
    print(s, sim(cfg, syms=[s]))
