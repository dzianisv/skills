import sys,statistics as st
sys.path.insert(0,'/workspace/btc-rule-audit'); sys.path.insert(0,'/workspace/btc-dip-backtests/scripts')
from audit import zone_tables, asof, fmt
from common import bitstamp_daily, binance_daily, weekly_bars
cm,p,s=zone_tables()
for name,days in [("Bitstamp",bitstamp_daily()),("Binance",binance_daily())]:
    c=[d[3] for d in days]; wk=weekly_bars(days)
    for w in wk:
        r=asof(cm,w['fri']); w['m']=r['mvrv'] if r else None
    print(name, days[0][0], days[-1][0])
    for a,b in [(0,0.8),(0,1.0),(1.0,2.0),(2.0,99)]:
        sel=[w for w in wk if w['m'] is not None and a<=w['m']<b]
        yrs=sorted({w['fri'].year for w in sel})
        for h in (180,365):
            rs=[c[w['i']+h]/w['close']-1 for w in sel if w['i']+h<len(c)]
            print(f"  MVRV {a}-{b} weeks={len(sel)} +{h}d {fmt(rs)}")
        if b<=1.0: print("    years:",yrs)
