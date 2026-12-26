---
name: credit-regime-dip-deployment
description: Credit-regime dip deployment — how to buy a stock or index dip (lump sum vs price ladder vs DCA) based on whether credit spreads are widening or narrowing. Widening = hybrid 50/25/25 tranches; narrowing = price ladder 25% x4 at -20/-25/-30/-35%. Use when asked about "dip deployment", "how to buy the dip", "ladder or DCA", "DCA vs lump sum", "lump sum or split", "tranche plan", "buy plan", or when a one-pager/report name is at -20% or deeper from its 252-day high.
---

# Credit-Regime Dip Deployment

> Governing skill: [`financial-advisor`](../financial-advisor/SKILL.md) is the entry point for any investing advice. Its proof gate governs this skill's output — every suggestion carries a book citation (title + author) or a backtest we ran (suite + head + OOS + n), checked against `backtests/hypotheses.md`; FAIL rows are banned advice, UNTESTED is watch-only.

Correct name for the strategy (Dec 16, 2026): **credit-regime dip deployment**.
One sentence: when a strong name falls 20–25% from its high, the credit
regime decides how the money goes in — fear (spreads widening) means deploy
fast in a hybrid split; calm (spreads narrowing) means buy deeper levels on
a price ladder. Deployment method is risk shaping, not alpha.

Privacy: this skill lives in a PUBLIC repo. No user's holdings, $ amounts,
share counts, or portfolio %. Sizing is % of portfolio only; $ math happens
at run time from private data, never written here.


## Suggestion only after proof — book or backtest (Dec 17, 2026)

Before ANY investing suggestion (buy, sell, sizing schedule, deployment
timing, ladder/DCA/lump, level, allocation), first show proof: either
(a) a book — title + author + what the book actually says, chapter/section
when known, never invented — or (b) a backtest — suite name + repo
head/commit + OOS numbers + sample size.

Exact parameters matter: a neighboring strategy tested (lump, split3,
split6) does NOT prove a different exact schedule (e.g. a 50/17/17/17
front-load). If the exact variant is untested, either run the backtest
first and then suggest, or present it explicitly as unproven
inference/watch-only, never as the recommendation. Sizing and drawdown
preference stay labeled as the user's choice / analyst's choice, not proof.
If book and backtest disagree, say so: the backtest decides
deployment-timing claims; the book decides business-quality framing only
where tested.

## Trigger — when this skill applies

- A name closes **−20% or −25% below its trailing 252-day closing high**
  (first close through the level; intraday touches do not count).
- The dip fires a LOOK, not an automatic buy: thesis/knife test first
  (earnings holding, filings clean, fall is market/sector-wide or a
  multiple reset, not a broken business). Deployment below assumes the
  look passed. Look failed = no deployment, whatever the regime.
- Freshness matters: a crossing in the last ~30 trading days is the proven
  zone. A stale crossing (crossed months ago, never recovered above −15%)
  is weaker — halve size or wait for a fresh cross.
- Index (VOO/QQQ): no dip tier is proven (index-dips backtest). Recurring
  buys stay automatic; this skill governs lump cash and single names.
  For lump index cash, lump wins median, split is drawdown insurance
  (lump-vs-split backtest) — user's drawdown preference decides.

## Credit regime — compute it, label the source

Real spread (display): ICE BofA US High Yield OAS, FRED `BAMLH0A0HYM2`,
free CSV no key: `https://fred.stlouisfed.org/graph/fredgraph.csv?id=BAMLH0A0HYM2`
(~1 trading day lag, ~3y history on this route). Print level % + change
over last 21 trading days in percentage points + label:
change > 0 = **WIDENING** (fear rising), change < 0 = **NARROWING** (calm).
Format: `Credit · HY spread 3.91% (+0.57pp in 21 trading days) · WIDENING`
(example values, Dec 15, 2026 pull).

The spread is risky yield minus safe (Treasury) yield — the risk premium.
It is NOT the fed funds rate and is never added to it.

Backtest proxy (long history): HYG/LQD price ratio, 21-day change.
Ratio falling = widening. Direction only; its % is not pp. Label
"HYG/LQD proxy" wherever used; never mix proxy and real spread silently.
Full display/color rules: `stocks-report` skill, "Credit spread — how
wide, in %". Widening is economy-red and entry-green — two meanings;
never color the regime word green alone.

**Reporting rule — no bare buy/deploy print.** Every printed deployment
verdict, tranche ticket, plan summary or dip-credit line carries on the
same print: (1) the credit-regime line above (HY OAS level, 21-trading-day
change, WIDENING/NARROWING) — the one-pager header-dedupe does not exempt
a standalone ticket or alert; and (2) for lump/index-cash deployment, the
Weinstein state — index vs its 30-week MA and whether that MA is rising
(the T-bills-until-above-a-rising-MA route, Scope boundary). A print
missing either context is a reporting defect, not a deployment signal.

## Deployment tables

### Widening → hybrid 50/25/25 (deploy fast, fear = forced sellers)

| Tranche | Size | Trigger |
|---|---|---|
| 1 | 50% | now, at/after the −20/−25% crossing close |
| 2 | 25% | price reaches −25% level OR +21 days, whichever first |
| 3 | 25% | price reaches −30% level OR +63 days, whichever first |

Time legs guarantee full deployment even if price recovers. A named
requires-check (e.g. monthly revenue print, earnings) may replace a time
leg — date alone never fires that tranche; verify the check first.

### Narrowing → price ladder 25% x4 (calm dips keep falling)

| Tranche | Size | Trigger |
|---|---|---|
| 1 | 25% | −20% level |
| 2 | 25% | −25% level |
| 3 | 25% | −30% level |
| 4 | 25% | −35% level |
| — | any unfilled | deploy at +126 days from event, whatever the price |

No time acceleration in narrowing: buying early in calm credit is the
measured mistake (lump in narrowing = worst median, deepest drawdown).

### Never

- **Pure time DCA** (equal monthly buys regardless of price/regime):
  dominated in drop-deployment backtest, both regimes.
- **Wait for momentum turn** (buy when price > 50-day MA): worst or
  near-worst in almost every cell. The bounce is mostly gone by then.
- **Adding deeper because it is cheaper**: −35/−40% entry tiers FAIL
  backtest. Deeper ≠ better.

## Stop-add (deep zone)

- Dip below **−35%** from 252-day closing high: STOP ADD, thesis review.
  Pending tranches stay pending until the user re-approves or edits plan.
- −40% is the hard cap variant for names already deep when the plan was
  written; state which cap the plan uses. Below cap = review, not buy.
- Thesis break at any depth (guidance cut, filing problem, story broken)
  also stops deployment — regime never overrides a broken thesis.

## Sizing (a choice, labelled — not a backtest output)

Backtests rank deployment methods; they do not set position size.
Sizing guidance, labelled as our choice every time it prints:
fresh trigger + widening + small existing weight: 1.5–2% of portfolio
total plan; stale/deep trigger or sector concentration: 0.5–1%;
single-name cap and sector cap checked before tranche 1. One trade can
fall much deeper (about 1 in 10 −25% entries reached −50%) — size so
that path is survivable without selling.

## buy-plans.yaml + alert flow

Standing plans live in a private goal file (amounts never in this skill):

```yaml
created: YYYY-MM-DD
plans:
  - ticker: TICKER
    total_usd: <usd>            # private; user can edit any time
    sizing_note: "<% range + whose choice>"
    source: <one-pager/report link>
    regime_at_plan: widening    # or narrowing; method follows regime
    method: hybrid              # hybrid | ladder
    require_credit: widening    # optional gate; omit for ladder plans
    stop_add_below_dip_pct: -35
    tranches:
      - pct: 50
        trigger: {type: now}
        trigger_text: "now (fresh -20% cross, credit widening)"
        status: pending         # pending | fired | confirmed | skipped
      - pct: 25
        trigger: {any: [{price_lte: <level>}, {date_gte: "YYYY-MM-DD"}]}
        trigger_text: "-25% level OR date, whichever first"
        status: pending
      - pct: 25
        trigger: {any: [{price_lte: <level>}, {date_gte: "YYYY-MM-DD"}]}
        trigger_text: "-30% level OR date, whichever first"
        status: pending
```

Alert flow (executed by `stocks-dip-alert` daily run, see its
"Buy-plan tranches" section): check live close, dip vs 252d closing
high, credit regime; trigger met + credit gate passed → send exact
ticket `BUY ~<shares> <TICKER> ~$<usd> (tranche i/n) — confirm after
placing`, mark `fired` with date + ticket. Stop-add breach → alert once
`STOP ADD <TICKER>, thesis review`, no ticket. `confirmed` only on the
user's word after they place the order themselves. **No agent ever
places an order.** Silence on no-trigger days.

Regime flips mid-plan: do not rewrite a running plan silently. Report
the flip; widening→narrowing argues pausing time legs (ladder logic),
narrowing→widening argues accelerating. User decides; plan file edited
only on their word.

## Missed tranche — place it now, never "don't chase" (Dec 17, 2026)

A fired tranche that wasn't placed gets placed now at the current
price, whatever the last few sessions did. Never advise "don't chase
the rally" or "re-price on the next dip alert" for a proven dip
trigger: missed-entry backtest (H-091) found, Pool30 OOS widening
after a +5% rally within 5 sessions (n=29), mean $1 at 252d buy-now
1.490 vs wait-for-retest 1.256 (retest came only 45% of the time),
next fresh alert 1.282, half/half 1.373. Two-days-late-and-flat also
favoured buying now (1.349 vs 1.172). Waiting wins the median
episode and loses the mean, because missed episodes are the big
recoveries. Regret compromise, labelled insurance: 63-day limit at
the setup price with a forced buy at expiry. Open-ended waiting is
banned advice.

## Evidence (backtests, dzianisv/NonFinancialAdviceAgents)

- **drop-deployment** (head `bea875b`): Mag-7 −20% events, OOS, median
  $1 after 252d — widening: hybrid 1.260, ladder 1.247, lump 1.233,
  DCA 1.214, wait-MA 1.197; narrowing: ladder 0.944, DCA 0.905,
  hybrid 0.887, lump 0.847. Ladder max drawdown −14.2% vs lump −22.8%
  (all-regime). At −25% widening, lump wins outright (1.380 vs ladder
  1.311) — deeper fresh trigger + fear = deploy faster.
- **dip-regime-gates**: −20% dip + credit widening OOS CAGR +35.4%,
  alpha +22.0% vs VOO; Mag-7 −25% widening median +24.85% @126d vs
  narrowing +3.50%. Plain −20% dip (knife-stack) +26.1% OOS.
- **index-dips**: Mag-7 pooled −25% PASS OOS (median +8.74% @42d);
  no VOO/QQQ tier proven; waiting for index dip loses to holding
  (hold CAGR 13.98% vs wait-−20% 7.21%).
- **lump-vs-split**: lump median 1.450 vs split-12 1.400 per $1 @36m;
  split first-year drawdown −6.4% vs lump −10.1%; split-3 ≈ lump.
  Split = insurance with a known price, not extra return.
- Safety filters on dip entry (PEG/earnings/congress stack) HURT median
  returns (knife-stack FAIL 6/6). Quality ranking is NOT risk control
  either (quality-in-dip 70d032d, Dec 17 2026: top tercile knife rate
  13.8% vs bottom 6.6% out of sample) — quality stays business
  description only, never a safety or sizing claim.

## Scope boundary — index cash and income are different problems (Dec 17, 2026)

This skill governs single-name dip tranches only. Two Dec 17 results
sit beside it and neither overwrites it:

- **Monthly income goes into the index on arrival** (Maggiulli,
  *Just Keep Buying*, ch.14; continuous-income 313c4024 — every
  reserve, valuation gate 9a4a19d, destination routing eb0600b and
  published book rule 5d42ea97 lost to immediate DCA for a
  contributor). Income never waits for a dip trigger.
- **Lump index cash in a drawdown, underwater objective: Weinstein
  30-week confirmation** (Weinstein 1988; underwater-deployment
  5988348f: T-bills until index above rising 30-week MA, then fully
  in; P(underwater 12m) 29%→2% today-like long history, median wait
  5 months / p90 17, V-shape cost ~30pp in 2020). Median-wealth
  objective still favours lump/split3 — name the objective.
  Dip names had the worst underwater profile tested, so the
  single-name tranches here stay small and sized as choice.

## Caveats — filter, not certificate

OOS = 2022–2026, one macro era; events cluster in crashes (effective
sample far below entry count); overlapping windows; Mag-7 is a
hindsight universe; HYG/LQD is a proxy; VOO/QQQ deployment cells
INCONCLUSIVE (few episodes, same direction). Medians describe many
trades, never the next one. Full limits: backtest skill,
"Out-of-sample limits — a filter, not a certificate".

## One-pager / report reference

When a `stocks-report` one-pager card or report row is at −20% or
deeper, print one dip-credit cycle line under the analyst rows
(label renamed Dec 16, 2026, Den: "it has to be not deployment, but
dip-credit cycle"), method only — no repeat of dip/regime/spread
already in the card header:
`Dip-credit cycle · <hybrid 50/25/25 | ladder 25x4> · tranches:
<levels/dates> · stop-add −35%`
(credit-regime-dip-deployment skill). No personal $/% on the card;
sizing in report text only. Above −20%: no dip-credit cycle line.

## Reflection log

- **2026-12-16 — display label renamed Deployment → Dip-credit cycle (Den).** Card/report row label only; skill/strategy name unchanged. Template above aligned with stocks-report header-dedupe (method only, no dip/regime repeat).

- **2026-12-16 — skill created (Den: "what is correct name for this
  strategy? build skill, refer in one pager in case of dip").** The
  method lived scattered: drop-deployment backtest verdict, buy-plans
  yaml, dip-alert tranche flow, sheet status colors. Named
  credit-regime dip deployment; widening hybrid / narrowing ladder
  tables, stop-add, yaml format and alert flow written once here;
  stocks-report card references it at −20% or deeper.
