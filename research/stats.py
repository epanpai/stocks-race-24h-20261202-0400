import gzip, json, math, statistics
KIT='/home/hatch/workspace/makefun/stocks-race-24h-20261202-0400-kit/stocks-race-24h-20261202-0400-kit/dataset/bars/'
def load(s):
    bars=[json.loads(l) for l in gzip.open(KIT+s+'.ndjson.gz','rt')]
    return {'t':[b['t'] for b in bars],
            'o':[int(b['o'])/1e7 for b in bars],
            'h':[int(b['h'])/1e7 for b in bars],
            'l':[int(b['l'])/1e7 for b in bars],
            'c':[int(b['c'])/1e7 for b in bars],
            'd':[int(b['o_depth'][0])/1e6 for b in bars]}
for s in ['NVDAX','QQQX','SPYX','TSLAX']:
    d=load(s); c=d['c']; rets=[math.log(c[i]/c[i-1])*10000 for i in range(1,len(c))]
    flat=sum(1 for i in range(1,len(c)) if c[i]==c[i-1])
    print(f"{s}: {c[0]:.2f} -> {c[-1]:.2f} ({(c[-1]/c[0]-1)*10000:+.1f} bps) 1m vol {statistics.pstdev(rets):.1f} bps flat {flat} depth {min(d['d']):.0f}-{max(d['d']):.0f} mean {statistics.mean(d['d']):.0f}")
    for k in range(6):
        a,b=k*240,(k+1)*240
        print(f"   slice{k} {a}-{b}: {(c[b-1]/c[a]-1)*10000:+7.1f} bps  range {(max(d['h'][a:b])/min(d['l'][a:b])-1)*10000:6.1f} bps")
