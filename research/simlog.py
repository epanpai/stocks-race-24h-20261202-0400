import sys; sys.path.insert(0,'/home/hatch/workspace/makefun/stocks-race-24h-20261202-0400/research')
from sim4 import DATA, ema, SYMS
import math
P=dict(fast=12,slow=26,donch_n=60,mom_bars=10,mom_bps=25,veto_bars=60,veto_bps=-50,trail_bps=100,target=500,break_bps=10,mkt_sym='SPYX',mkt_bars=60,mkt_bps=0)
def run():
    ema_f={s:ema(DATA[s]['c'],P['fast']) for s in SYMS}
    ema_s={s:ema(DATA[s]['c'],P['slow']) for s in SYMS}
    cash=1000.0; qty={s:0.0 for s in SYMS}; pending=[]
    st={s:{'riding':False,'peak':0.0} for s in SYMS}
    orders_log=[]
    for i in range(1440):
        if pending and i>0:
            for s,side,amt in pending:
                D=DATA[s]['d'][i]; o=DATA[s]['o'][i]
                if side=='buy':
                    spend=amt*0.9996; price=o*1.0002*(1+spend/D)
                    qty[s]+=spend/price; cash-=amt
                else:
                    q=min(amt,qty[s]); v=q*o; price=o*0.9998/(1+v/D); gross=q*price
                    cash+=gross*0.9996; qty[s]-=q
            pending=[]
        if i==1439: break
        for s in SYMS:
            d=DATA[s]; c=d['c'][i]
            prev_h=d['h'][max(0,i-P['donch_n']):i]
            dh=max(prev_h) if prev_h else -1e18
            backM=d['c'][i-P['mom_bars']] if i>=P['mom_bars'] else None
            retM=math.log(c/backM)*10000 if backM else None
            backV=d['c'][i-P['veto_bars']] if i>=P['veto_bars'] else None
            retV=math.log(c/backV)*10000 if backV else None
            backMkt=DATA['SPYX']['c'][i-P['mkt_bars']] if i>=P['mkt_bars'] else None
            mkt_ok = backMkt is None or math.log(DATA['SPYX']['c'][i]/backMkt)*10000>0
            up=ema_f[s][i] is not None and ema_s[s][i] is not None and ema_f[s][i]>ema_s[s][i]
            if c>dh*(1+P['break_bps']/10000) and up and mkt_ok and retM is not None and retM>P['mom_bps'] and not (retV is not None and retV<P['veto_bps']):
                st[s]['riding']=True; st[s]['peak']=c
            if st[s]['riding']:
                if c>st[s]['peak']: st[s]['peak']=c
                if ((st[s]['peak']/c)-1)*10000>=P['trail_bps']: st[s]['riding']=False
            want=P['target'] if st[s]['riding'] else 0.0
            pos=qty[s]*c
            if want>0 and pos<want-99 and cash>=100:
                pending.append((s,'buy',100.0)); orders_log.append((i,'buy',s,100.0))
            elif want==0 and pos>0.5:
                q=min(102.0/c,qty[s]); pending.append((s,'sell',q)); orders_log.append((i,'sell',s,round(q,4)))
    return orders_log
for o in run(): print(o)
