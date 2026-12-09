import sys; sys.path.insert(0,'/workspace/btc-dip-backtests/scripts')
from common import binance_daily,bitstamp_daily,gate_flags
for n,days in [("Bitstamp",bitstamp_daily()),("Binance",binance_daily())]:
    c=[d[3] for d in days]; g=gate_flags(days); only_ma=0
    for i in range(len(c)):
        mx=max(c[max(0,i-363):i+1])
        if g[i] and not (c[i]/mx-1<=-0.10): only_ma+=1
    print(n,"days where gate true only because of the MA leg:",only_ma,"of",len(c))
