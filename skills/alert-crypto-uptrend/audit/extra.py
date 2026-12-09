import sys,statistics as st
sys.path.insert(0,'/workspace/btc-dip-backtests/scripts')
from common import binance_daily,bitstamp_daily,weekly_bars
for name,days in [("Bitstamp",bitstamp_daily()),("Binance",binance_daily())]:
    c=[d[3] for d in days]; l=[d[2] for d in days]; wk=weekly_bars(days)
    def o1(sel):
        r=[min(l[w['i']+1:w['i']+29])>=w['lo'] and c[w['i']+28]>w['close'] for w in sel if w['i']+28<len(days)]
        return f"{sum(r)}/{len(r)}={st.mean(r)*100:.1f}%"
    print(name,"O1 all loc>0.67 weeks:",o1([w for w in wk if w['loc']>0.67]),"| gate loc>0.67:",o1([w for w in wk if w['gate'] and w['loc']>0.67]),"| all weeks:",o1(wk))
