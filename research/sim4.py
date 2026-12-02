"""Multi-symbol sim for stocks-race dev window. Fill model = harness engine.ts
(float approx, validated on BTC windows to within a few cents):
 buy $N at next open: spend=N*0.9996, price=open*1.0002*(1+spend/D), qty=spend/price
 sell qty at next open: v=qty*open, price=open*0.9998/(1+v/D), proceeds=qty*price*0.9996
 D = o_depth of fill bar /1e6 (USDC). Decision at close of bar i fills at open of i+1.
 $100 buy steps / $102 sell steps, max 1 order per symbol per bar.
"""
import gzip, json, math, statistics, itertools, sys
KIT='/home/hatch/workspace/makefun/stocks-race-24h-20261202-0400-kit/stocks-race-24h-20261202-0400-kit/dataset/bars/'
SYMS=['NVDAX','QQQX','SPYX','TSLAX']
def load(s):
    bars=[json.loads(l) for l in gzip.open(KIT+s+'.ndjson.gz','rt')]
    return {'o':[int(b['o'])/1e7 for b in bars],'h':[int(b['h'])/1e7 for b in bars],
            'l':[int(b['l'])/1e7 for b in bars],'c':[int(b['c'])/1e7 for b in bars],
            'd':[int(b['o_depth'][0])/1e6 for b in bars]}
DATA={s:load(s) for s in SYMS}
def ema(closes, span):
    k=2/(span+1); out=[]; v=None; warm=[]
    for c in closes:
        if v is None:
            warm.append(c)
            if len(warm)==span: v=sum(warm)/span
            out.append(v)
        else:
            v+=k*(c-v); out.append(v)
    return out

def sim(params, lo=0, hi=1440, syms=SYMS):
    n=hi-lo
    ema_f={s:ema(DATA[s]['c'][lo:hi],params['fast']) for s in syms}
    ema_s={s:ema(DATA[s]['c'][lo:hi],params['slow']) for s in syms}
    cash=1000.0; qty={s:0.0 for s in syms}; trades=0; fees=0.0
    peak_eq=1000.0; maxdd=0.0; pending=[]  # (sym, side, amt_or_qty)
    st={s:{'riding':False,'peak':0.0,'peak_bar':-1,'entry':None} for s in syms}
    target=params['target']
    for i in range(n):
        if pending and i>0:
            for s,side,amt in pending:
                D=DATA[s]['d'][lo+i]; o=DATA[s]['o'][lo+i]
                if side=='buy':
                    spend=amt*0.9996; price=o*1.0002*(1+spend/D)
                    if qty[s]==0: st[s]['entry']=price
                    qty[s]+=spend/price; cash-=amt; fees+=amt-spend
                else:
                    q=min(amt,qty[s]); v=q*o
                    price=o*0.9998/(1+v/D); gross=q*price
                    cash+=gross*0.9996; fees+=gross*0.0004; qty[s]-=q
                    if qty[s]<1e-9: st[s]['entry']=None
                trades+=1
            pending=[]
        eq=cash+sum(qty[s]*DATA[s]['c'][lo+i] for s in syms)
        if eq>peak_eq: peak_eq=eq
        dd=(peak_eq-eq)/1000.0
        if dd>maxdd: maxdd=dd
        if i==n-1: break
        for s in syms:
            d=DATA[s]; c=d['c'][lo+i]
            prev_h=d['h'][lo+max(0,i-params['donch_n']):lo+i]
            dh=max(prev_h) if prev_h else -1e18
            backM=d['c'][lo+i-params['mom_bars']] if i>=params['mom_bars'] else None
            retM=math.log(c/backM)*10000 if backM else None
            backV=d['c'][lo+i-params['veto_bars']] if i>=params['veto_bars'] else None
            retV=math.log(c/backV)*10000 if backV else None
            up=ema_f[s][i] is not None and ema_s[s][i] is not None and ema_f[s][i]>ema_s[s][i]
            bb=params.get('break_bps',0)
            mkt_ok=True
            if params.get('mkt_sym'):
                ms=params['mkt_sym']; mb=params.get('mkt_bars',60); mth=params.get('mkt_bps',0)
                backMkt=DATA[ms]['c'][lo+i-mb] if i>=mb else None
                mkt_ok = backMkt is not None and math.log(DATA[ms]['c'][lo+i]/backMkt)*10000>mth
            if c>dh*(1+bb/10000) and up and mkt_ok and retM is not None and retM>params['mom_bps'] and not (retV is not None and retV<params['veto_bps']):
                if not st[s]['riding']: st[s]['peak_bar']=i
                st[s]['riding']=True; st[s]['peak']=c
            if st[s]['riding']:
                if c>st[s]['peak']: st[s]['peak']=c; st[s]['peak_bar']=i
                tb=params.get('trail_by_sym',{}).get(s,params['trail_bps'])
                if params.get('ratchet') and st[s].get('entry') and (st[s]['peak']/st[s]['entry']-1)*10000>=params['ratchet'][0]:
                    tb=params['ratchet'][1]
                if ((st[s]['peak']/c)-1)*10000>=tb: st[s]['riding']=False
                if params.get('rev_bps') and retM is not None and retM< -params['rev_bps']: st[s]['riding']=False
                if params.get('take_bps') and st[s].get('entry') and (c/st[s]['entry']-1)*10000>=params['take_bps']: st[s]['riding']=False
                if params.get('stall_bars') and i-st[s]['peak_bar']>=params['stall_bars']: st[s]['riding']=False
                if params.get('stop_bps') and st[s].get('entry') and (st[s]['entry']/c-1)*10000>=params['stop_bps']: st[s]['riding']=False
                if params.get('ema_exit') and not up: st[s]['riding']=False
            want=target if st[s]['riding'] else 0.0
            pos=qty[s]*c
            if want>0 and pos<want-99 and cash>=100:
                pending.append((s,'buy',100.0))
            elif want==0 and pos>0.5:
                pending.append((s,'sell',min(102.0/c,qty[s])))
    for s in syms:
        if qty[s]>0:
            D=DATA[s]['d'][hi-1]; v=qty[s]*DATA[s]['c'][hi-1]
            price=DATA[s]['c'][hi-1]*0.9998/(1+v/D); gross=qty[s]*price
            cash+=gross*0.9996; fees+=gross*0.0004; qty[s]=0
    return {'pnl':round(cash-1000.0,2),'trades':trades,'maxdd':round(maxdd*100,2),'fees':round(fees,2)}

if __name__=='__main__':
    base=dict(fast=12,slow=26,donch_n=20,mom_bars=10,mom_bps=25,veto_bars=60,veto_bps=-50,trail_bps=100,target=500)
    print('base full :', sim(base))
    print('base half1:', sim(base,0,720))
    print('base half2:', sim(base,720,1440))
    # buy and hold each symbol alone (target 500, always riding) for reference
    for s in SYMS:
        print('B&H 500', s, sim(dict(base, mom_bps=-1e9, veto_bps=-1e9, trail_bps=10**9, donch_n=1, fast=2, slow=3), syms=[s]))
