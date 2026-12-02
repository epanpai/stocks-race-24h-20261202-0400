import sys; sys.path.insert(0,'/home/hatch/workspace/makefun/stocks-race-24h-20261202-0400/research')
from sim4 import DATA, ema
import math
SYMS=['NVDAX','QQQX','SPYX','TSLAX']
P=dict(fast=12,slow=26,donch_n=60,mom_bars=10,mom_bps=25,veto_bars=60,veto_bps=-50,trail_bps=100,target=500,break_bps=10)
def diag(lo,hi):
    cash=1000.0; qty={s:0.0 for s in SYMS}; pending=[]
    ema_f={s:ema(DATA[s]['c'][lo:hi],P['fast']) for s in SYMS}
    ema_s={s:ema(DATA[s]['c'][lo:hi],P['slow']) for s in SYMS}
    st={s:{'riding':False,'peak':0.0,'entry':None,'entry_bar':None} for s in SYMS}
    n=hi-lo
    for i in range(n):
        if pending and i>0:
            for s,side,amt in pending:
                D=DATA[s]['d'][lo+i]; o=DATA[s]['o'][lo+i]
                if side=='buy':
                    spend=amt*0.9996; price=o*1.0002*(1+spend/D)
                    qty[s]+=spend/price; cash-=amt
                    if st[s]['entry'] is None: st[s]['entry']=price; st[s]['entry_bar']=lo+i
                else:
                    q=min(amt,qty[s]); v=q*o; price=o*0.9998/(1+v/D); gross=q*price
                    cash+=gross*0.9996; qty[s]-=q
                    if qty[s]<1e-9 and st[s]['entry']:
                        print(f"  {s} roundtrip bars {st[s]['entry_bar']}-{lo+i} entry ${st[s]['entry']:.2f} exit ${price:.2f} pnl {(price/st[s]['entry']-1)*10000:+.0f} bps")
                        st[s]['entry']=None
            pending=[]
        if i==n-1: break
        for s in SYMS:
            d=DATA[s]; c=d['c'][lo+i]
            prev_h=d['h'][lo+max(0,i-P['donch_n']):lo+i]
            dh=max(prev_h) if prev_h else -1e18
            backM=d['c'][lo+i-P['mom_bars']] if i>=P['mom_bars'] else None
            retM=math.log(c/backM)*10000 if backM else None
            backV=d['c'][lo+i-P['veto_bars']] if i>=P['veto_bars'] else None
            retV=math.log(c/backV)*10000 if backV else None
            up=ema_f[s][i] is not None and ema_s[s][i] is not None and ema_f[s][i]>ema_s[s][i]
            if c>dh*(1+P['break_bps']/10000) and up and retM is not None and retM>P['mom_bps'] and not (retV is not None and retV<P['veto_bps']):
                st[s]['riding']=True; st[s]['peak']=c
            if st[s]['riding']:
                if c>st[s]['peak']: st[s]['peak']=c
                if ((st[s]['peak']/c)-1)*10000>=P['trail_bps']: st[s]['riding']=False
            want=P['target'] if st[s]['riding'] else 0.0
            pos=qty[s]*c
            if want>0 and pos<want-99 and cash>=100: pending.append((s,'buy',100.0))
            elif want==0 and pos>0.5: pending.append((s,'sell',min(102.0/c,qty[s])))
    print('cash end', round(cash,2))
print('== HALF 2 (720-1440) =='); diag(720,1440)
print('== HALF 1 (0-720) =='); diag(0,720)
