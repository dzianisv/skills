"""Audit of alert-crypto-uptrend KNIFE / INTEREST rules. Stdlib only.
Data: Bitstamp BTC/USD daily 2014-09.., Binance BTCUSDT 2017-08.., CoinMetrics community
(MVRV, mcap, supply, issuance), Bitview supply_in_profit (true date = label-2, re-calibrated).
"""
import sys, datetime, statistics as st
sys.path.insert(0,'/workspace/btc-dip-backtests/scripts')
from common import binance_daily, bitstamp_daily, weekly_bars
from interest import coinmetrics, bitview_supply_in_profit

H=[30,90,180,365]
def fmt(rs):
    if not rs: return "n=0"
    return f"n={len(rs)} med {st.median(rs)*100:+.1f}% mean {st.mean(rs)*100:+.1f}% win {st.mean([r>0 for r in rs])*100:.0f}%"

def fwd(closes,i,h):
    return closes[i+h]/closes[i]-1 if i+h<len(closes) else None

def zone_tables():
    cm={}; iss=[]
    for row in coinmetrics():
        d=datetime.date.fromisoformat(row["time"][:10])
        try:
            mvrv=float(row["CapMVRVCur"]); mcap=float(row["CapMrktCurUSD"]); s=float(row["SplyCur"]); iu=float(row["IssTotUSD"])
        except (KeyError,TypeError,ValueError): continue
        iss.append((d,iu)); cm[d]=dict(mvrv=mvrv,sply=s,realized=(mcap/mvrv)/s,price=mcap/s)
    iss.sort(); v=[x for _,x in iss]; puell={}
    for i,(d,_) in enumerate(iss):
        if i>=364: puell[d]=v[i]/(sum(v[i-364:i+1])/365)
    return cm,puell,bitview_supply_in_profit()

def asof(t,d,lag=0):
    d=d-datetime.timedelta(days=lag)
    for _ in range(10):
        if d in t: return t[d]
        d-=datetime.timedelta(days=1)
    return None

def run(name,days,cm,puell,sip,lag=0):
    print(f"\n######## {name} {days[0][0]}..{days[-1][0]}  (zone data lag {lag}d)")
    closes=[d[3] for d in days]; lows=[d[2] for d in days]
    wk=weekly_bars(days)
    for w in wk:
        row=asof(cm,w["fri"],lag); p=asof(puell,w["fri"],lag); s=asof(sip,w["fri"],lag)
        ch=[]
        if row: ch+= [row["mvrv"]<1.0, w["close"]<=1.10*row["realized"]]
        if p is not None: ch.append(p<0.5)
        if s is not None and row: ch.append(s/row["sply"]<0.55)
        w["zone"]=len(ch)>=2 and sum(ch)>=2
        w["mvrv"]=row["mvrv"] if row else None
        w["pr"]=w["close"]/row["realized"] if row else None
    def R(sel,h): return [r for r in (fwd(closes,w["i"],h) for w in sel) if r is not None]
    def show(label,sel):
        print(f"  {label}")
        for h in H: print(f"     +{h}d: {fmt(R(sel,h))}")
    allw=wk
    knife=[w for w in wk if w["run"]==1]
    gate=[w for w in wk if w["gate"]]
    gate_nonknife=[w for w in wk if w["gate"] and w["loc"]>=0.33]
    print("== KNIFE forward returns from Friday close ==")
    show("ALL weeks (unconditional base)",allw)
    show("gate-on weeks, any loc (drawdown base)",gate)
    show("gate-on, loc>=0.33 (non-knife drawdown weeks)",gate_nonknife)
    show("KNIFE first week (run==1)",knife)
    # wait-for-new-low strategy
    print("== KNIFE: buy at signal close vs WAIT (limit at week low, fill if new low within 28d, else buy close day 28); value measured at signal+H ==")
    for lab,sel in [("KNIFE first week",knife),("gate non-knife weeks",gate_nonknife)]:
        adv=[]; disc=[]; filled=0; n=0
        out={h:([],[]) for h in H}
        for w in sel:
            i=w["i"]
            if i+28>=len(days): continue
            n+=1
            fill=None
            for j in range(i+1,i+29):
                if lows[j]<w["lo"]: fill=w["lo"]; break
            if fill is None: entry=closes[i+28]
            else: entry=fill; filled+=1
            adv.append(w["close"]/entry-1)
            mn=min(lows[i+1:i+29]); disc.append(mn/w["close"]-1)
            for h in H:
                if i+h<len(closes):
                    out[h][0].append(closes[i+h]/w["close"]-1); out[h][1].append(closes[i+h]/entry-1)
        print(f"  {lab}: n={n} limit filled {filled}/{n}; entry advantage of waiting med {st.median(adv)*100:+.1f}% mean {st.mean(adv)*100:+.1f}% win {st.mean([a>0 for a in adv])*100:.0f}%; deepest low within 28d vs signal close med {st.median(disc)*100:+.1f}%")
        for h in H:
            a,b=out[h]
            if a: print(f"     +{h}d  buy-now {fmt(a)} | wait {fmt(b)}")
    # oracle
    orc=[min(closes[w['i']+1:w['i']+29])/w['close']-1 for w in knife if w['i']+28<len(days)]
    print(f"  ORACLE best close within 28d vs knife close (unattainable bound): med {st.median(orc)*100:+.1f}%")
    # mechanical check: new low rate by distance of close above week low
    print("== New-low-28d is it mechanical? rate by close-to-low distance (all weeks, gate ignored) ==")
    bins=[(0,0.02),(0.02,0.04),(0.04,0.07),(0.07,0.12),(0.12,9)]
    for a,b in bins:
        for lab,f in [("loc<0.33",lambda w:w["loc"]<0.33),("loc>=0.33",lambda w:w["loc"]>=0.33)]:
            sel=[w for w in wk if f(w) and a<=w["close"]/w["lo"]-1<b and w["i"]+28<len(days)]
            if sel:
                r=[min(lows[w['i']+1:w['i']+29])<w['lo'] for w in sel]
                print(f"   dist {a*100:.0f}-{b*100:.0f}% {lab}: new-low {st.mean(r)*100:.1f}% n={len(sel)}")
    for lab,f in [("loc<0.33 NO gate (bull-market weak closes)",lambda w:w["loc"]<0.33 and not w["gate"])]:
        sel=[w for w in wk if f(w) and w["i"]+28<len(days)]
        r=[min(lows[w['i']+1:w['i']+29])<w['lo'] for w in sel]
        print(f"   {lab}: new-low {st.mean(r)*100:.1f}% n={len(sel)}")
        show(lab,sel)
    # INTEREST
    print("== INTEREST RETURNED vs value-zone baselines ==")
    sig=[]; inrun=False
    for w in wk:
        q=w["loc"]>0.67 and w["zone"]
        if q and not inrun: sig.append(w)
        inrun=q
    zonew=[w for w in wk if w["zone"]]
    zent=[]; prev=False
    for w in wk:
        if w["zone"] and not prev: zent.append(w)
        prev=w["zone"]
    zone_knife=[w for w in zonew if w["loc"]<0.33]
    print(f"  signals: {[str(w['fri']) for w in sig]}")
    print(f"  zone episodes (entries): {[str(w['fri']) for w in zent]}")
    show("INTEREST signal (first week of run)",sig)
    show("EVERY value-zone week (= weekly DCA while zone holds, per-buy)",zonew)
    show("first week of each zone episode (buy on zone entry)",zent)
    show("value-zone weeks that are KNIFE-type (loc<0.33)",zone_knife)
    def o1(sel):
        r=[min(lows[w['i']+1:w['i']+29])>=w['lo'] and closes[w['i']+28]>w['close'] for w in sel if w['i']+28<len(days)]
        return f"{sum(r)}/{len(r)}={st.mean(r)*100:.1f}%" if r else "n/a"
    print(f"  O1 metric: INTEREST {o1(sig)} | every zone week {o1(zonew)} | zone loc>0.67 all weeks {o1([w for w in zonew if w['loc']>0.67])} | zone loc<0.33 {o1(zone_knife)}")
    # per-episode: DCA avg cost vs interest-signal entry price
    print("== Per zone episode: weekly DCA avg cost vs first INTEREST entry vs episode min close ==")
    eps=[]; cur=None
    for w in wk:
        if w["zone"]:
            if cur is None: cur=[]
            cur.append(w)
        elif cur is not None:
            eps.append(cur); cur=None
    if cur: eps.append(cur)
    for e in eps:
        dca=len(e)/sum(1/w["close"] for w in e)
        s=[w for w in sig if e[0]["fri"]<=w["fri"]<=e[-1]["fri"]]
        mnc=min(w["close"] for w in e)
        i_end=e[-1]["i"]; later=closes[i_end+365] if i_end+365<len(closes) else None
        sx=f"{s[0]['close']:,.0f} ({s[0]['fri']}) n_sig={len(s)}" if s else "none"
        print(f"   {e[0]['fri']}..{e[-1]['fri']} weeks={len(e)} DCA avg {dca:,.0f} | interest entry {sx} | min wk close {mnc:,.0f} | close 365d after ep end {later if later is None else f'{later:,.0f}'}")
    # MVRV bands (staged accumulation idea)
    print("== Forward returns by MVRV band (all weeks with MVRV) ==")
    for a,b in [(0,0.8),(0.8,1.0),(1.0,1.2),(1.2,1.5),(1.5,2.0),(2.0,2.5),(2.5,99)]:
        sel=[w for w in wk if w["mvrv"] is not None and a<=w["mvrv"]<b]
        nep=0; prev=None
        for w in sel:
            if prev is None or (w["fri"]-prev).days>7: nep+=1
            prev=w["fri"]
        print(f"   MVRV {a}-{b}: weeks={len(sel)} runs={nep}  +180d {fmt(R(sel,180))} | +365d {fmt(R(sel,365))}")
    last=wk[-1]
    print(f"LAST WEEK {last['fri']} close {last['close']:,.0f} loc {last['loc']:.2f} gate {last['gate']} mvrv {last['mvrv']} price/realized {last['pr']} zone {last['zone']}")

if __name__=="__main__":
    cm,puell,sip=zone_tables()
    lag=int(sys.argv[1]) if len(sys.argv)>1 else 0
    run("Bitstamp BTC/USD",bitstamp_daily(),cm,puell,sip,lag)
    run("Binance BTCUSDT",binance_daily(),cm,puell,sip,lag)
