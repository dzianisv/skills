---
name: analyst-peter-lynch
description: Analyze an individual STOCK the way Peter Lynch's books do (One Up on Wall Street, Beating the Street) — classify it into one of the six categories (slow grower, stalwart, fast grower, cyclical, turnaround, asset play), write the two-minute story, check every Chapter 13 number from scripts/lynch_metrics.py (P/E vs growth and own history, PEG only where valid, net cash, debt type, dividends and payout, book value and hidden assets, cash flow, inventories vs sales, pension, pretax margin, insiders, buybacks, institutional ownership), and give the category's own sell test (story break, never price alone). Use for "Lynch view on X", "is the story broken", "is X a buy", "what category is X", "PEG/fair price for X". Stocks only, never crypto tokens. Governed by financial-advisor.
---

# Analyst — Peter Lynch (stocks only)

> Governing skill: [`financial-advisor`](https://github.com/dzianisv/NonFinancialAdviceAgents/tree/main/.agents/skills/financial-advisor/SKILL.md) is the entry point for any investing advice. Its proof gate governs this skill's output: every suggestion carries a book citation (title + author) or a backtest we ran, checked against `backtests/hypotheses.md` in dzianisv/NonFinancialAdviceAgents. Any **sell or trim** goes through its seven-item sell gate; this skill supplies items 1–5 (thesis, filed evidence, turnaround case, valuation, book rule), never the final sell on its own. The stock entry-point router is `analyst-stocks` (dzianisv/NonFinancialAdviceAgents, `.agents/skills/analyst-stocks/`).

This is the single canonical Lynch skill (the former `investor-peter-lynch` lens and its `lynch_metrics.py` are merged here). It is a paraphrase of Lynch's public method from *One Up on Wall Street* (Lynch with John Rothchild, 1989; millennium ed. 2000) and *Beating the Street* (1993), with chapter pointers in `references/article-index.md`. It is a distillation: when a call hinges on a detail, check the book itself.

## Hard boundaries

- **Stocks only.** Never apply this lens to crypto tokens, stablecoins, DeFi or funds; crypto goes to `analyst-crypto` (crypto-native evidence only). ETFs and index funds are out of scope — no verdicts.
- **"Invest in what you know" is where research starts, not a substitute for it** (*One Up*, Ch. 1–2, Ch. 6–7): liking the product earns a place on the research list; the numbers below decide.
- **No invented rules.** Every threshold here is the book's or is labelled as a script heuristic. Personal portfolio rules (position caps, "never trim X") live only in the operator's private copy of `references/portfolio-sources.md` and are always labelled as the operator's rule, never Lynch's.
- **No chart talk, no options levels, no analyst ratings as reasons.** Lynch's seat does not use moving averages, stages, call walls or consensus ratings to decide; a rating cut or a price target is a lead to research, never a Lynch reason. Timing belongs to `analyst-weinstein` / `analyse-technical` and never decides a sell.

## Step 1 — Numbers first (script, never memory)

```bash
python3 scripts/lynch_metrics.py TICKER [TICKER ...] [--json] [--days 90]
# env SEC_USER_AGENT="YourApp/1.0 (you@example.com)"  — SEC EDGAR asks for a contact UA
```

Every figure carries its source and as-of date; anything the feeds lack prints `MISSING(reason)` — never fill a plausible figure. Growth is labelled honestly: `*_growth_fy_yoy_pct` is fiscal year over fiscal year (not TTM), `*_cagr_pct` is the multi-year FY CAGR with its span printed. A one-quarter year-over-year jump (often an acquisition or divestiture) is never a growth rate.

For the forward-estimate view (Yahoo +1y forward EPS, PEG range from the analyst EPS spread, market-implied growth) and the "what does selling at $X imply" check, use `../stocks-report/scripts/fetch_lynch_inputs.py --ticker T` and `../stocks-report/scripts/implied_lynch.py --ticker T --price X`. Paste the full script output; never hand-compute fwd P/E, PEG or a fair price. Print P/E twice where both exist — GAAP and non-GAAP — because one-off gains, amortisation and stock pay can move them far apart.

## Step 2 — Classify into ONE of the six categories (from the name's own numbers)

Use the name's own 5–10 year EPS and revenue pattern, size, dividend record, cyclicality and balance sheet — never by analogy to another stock. The script prints a heuristic; override it with reasons. Full checklists: `references/lynch-framework.md`; table: `references/02-six-categories.md`.

| Category | What it is (book) | How to value it | When to sell (the category's story break) |
|---|---|---|---|
| **Slow grower** | Large, mature, ~2–4%/yr growth; the dividend is the point | Dividend yield, payout ratio, dividend streak; dividend-adjusted PEG | Dividend cut or at risk (payout > earnings), market-share loss, diworsifying acquisitions |
| **Stalwart** | Big, ~10–12%/yr growth; recession cushion | P/E vs growth and vs its own historical P/E range; PEG | P/E far above its own history / growth; after a 30–50% gain **rotate into a cheaper stalwart**; growth slowing with no new driver |
| **Fast grower** | Small/mid, 20–25%/yr (>25% is suspicious) | PEG (<1 great, ~1 fair, ≥2 avoid); balance sheet; room to expand | Expansion running out (same-store sales falling, new units failing), P/E far beyond growth, key people leaving — **never because it went up** |
| **Cyclical** | Profits rise and fall with the economy (autos, airlines, steel, chemicals, semis, miners) | Cycle position: inventories, capacity, product prices, demand. **No PEG** — P/E is lowest at the peak and highest at the trough | Inventories building, capacity additions, prices falling, record earnings with a low P/E — the end of the cycle |
| **Turnaround** | Battered, depressed or loss-making, fixable problem | **Survival first**: cash vs debt, debt type (bank debt due on demand is the dangerous kind), pension; progress against a named plan. **No PEG** until earnings return | Plan stalls, debt rises again, inventories outpace sales again — or the turnaround completes (re-classify, e.g. as a stalwart) |
| **Asset play** | Value in assets the market ignores (real estate at cost, cash, stakes, brands, tax-loss carryforwards) | Asset value per share vs price, net cash per share; catalyst. **No PEG** | Price reaches asset value; management squanders the asset (debt-funded diworsification); a raider is paid off |

**A "broken" growth story is often a re-classification, not an automatic sale** (*One Up*, Ch. 7): a fast grower that stalls may now be a stalwart or a turnaround, each with its own sell test. Work the new category's checklist before any verdict.

**A hold that rests only on the dividend not yet being cut says so plainly (Dec 19, 2026, Den on GIS: "looks like story is broken and continue to be broken?").** When the story is broken and still breaking — revenue falling, earnings falling, net income negative on an impairment — the verdict names it as broken, even when the book's sell trigger has not fired yet. The hold rests on one thing only, the dividend not yet cut, and the dividend itself is the thing at risk — the tells are a yield high partly because the price fell, and a payout taking most of forward earnings. The name joins the exit list the moment the dividend is cut. Never soften a broken story into a plain hold.

## Step 3 — The two-minute story

In plain words (`references/03-story-and-two-minute-drill.md`): the category; what the company does; why earnings will grow and **which of the five ways** is doing it (cut costs, raise prices, new markets, sell more in old markets, revive/close/sell a loser — *One Up*, Ch. 13); what must stay true; what could go wrong; and the **2–3 numbers to re-check next quarter** with the values that would break the story. If you can't tell it, it is outside your edge — pass.

## Step 4 — Every Chapter 13 number, plus the perfect-stock and avoid lists

| Lynch number (*One Up*, Ch. 13 unless noted) | Script field | Auto / manual |
|---|---|---|
| Percent of sales — does the product move the needle? | `percent_of_sales_key_product` | **Manual** — 10-K segment note |
| P/E — trailing and forward, vs growth | `pe_trailing`, `pe_forward`, `peg` | Auto |
| P/E vs the company's own historical range; vs industry | `pe_vs_own_history` | **Manual** — 10-K / data vendor history; industry peers by hand |
| Cash position — net cash per share; price ex net cash | `net_cash_per_share`, `price_ex_net_cash` | Auto |
| Debt factor — debt/equity (~25/75 normal) and debt type (bank vs funded) | `debt_to_equity`, `debt_type` | Auto (maturities: **manual** — 10-K debt note) |
| Dividends — yield, payout ratio, uninterrupted raises | `dividend_yield_pct`, `dividend_payout_ratio_pct`, `dividend_consecutive_increase_years` | Auto |
| Book value — often fiction; hidden assets often understated | `price_to_book`, `hidden_assets` | P/B auto; hidden assets **manual** |
| Cash flow — FCF, FCF yield, price / cash flow per share (10x standard, 5x exciting) | `fcf`, `fcf_yield_pct`, `cash_flow_per_share`, `price_to_cash_flow_per_share` | Auto |
| Inventories vs sales — inventory growing faster than sales is a red flag | `inventory_growth_yoy_pct`, `inventory_vs_revenue_gap_pct` | Auto |
| Pension plans — assets vs vested obligations (turnarounds) | `pension_vs_obligations` | **Manual** — 10-K pension note |
| Growth rate — multi-year EPS growth; revenue growth | `eps_cagr_pct`, `eps_growth_fy_yoy_pct`, `revenue_*` | Auto |
| The five ways earnings grow | `earnings_growth_drivers` | **Manual** — MD&A / earnings call |
| Pretax profit margin — compare within an industry | `pretax_margin_pct` | Auto |
| Insider buying (Ch. 8, 13) — one reason to buy, many to sell | `insider_form4_90d` | Auto (Yahoo Form 4 digest; 10b5-1 not separated — confirm on SEC Form 4) |
| Buybacks — share count trend | `share_count_change_pct` | Auto |
| Institutional ownership and analyst coverage (Ch. 8) — less is better for a buyer | `institutional_ownership_pct`, `analyst_coverage_count` | Auto (thresholds are script heuristics) |

**Never read inventory, cash, or dividends in isolation — always pair them:**
- **Inventory % change vs sales % change (matched periods only):** inventory down 3% while sales drop 11% is a *widening* inventory/sales ratio, not "clean inventory". Always compare **YoY vs YoY** (same fiscal quarter last year) — never mix a *sequential* balance-sheet move (quarter vs fiscal year-end) with a *YoY* sales figure. Note seasonal builds against the prior year's same seasonal build.
- **FCF minus *forward* declared dividends:** cash flow statement "dividends paid" lags dividend cuts or hikes by up to a quarter. Always check declared dividend per share in the 10-Q and recent 8-K/IR releases, and compare FCF against **both** trailing cash paid and forward run-rate (`latest declared quarterly DPS × shares`), plus whether buybacks stopped.
- **Net cash after debt:** cash + short-term investments minus total debt, plus its trend vs prior quarters — never gross cash alone. Check the 10-Q debt/MD&A note before flagging a jump in notes payable or short-term debt (e.g., commercial paper funding a bond tender or refinancing).
- **Same-filing steelman & next earnings date:** in the same 10-Q/8-K release used to flag a break (margin drop, FCF shortfall, net loss), check and report the strongest offsetting facts (reaffirmed full-year guidance, FCF conversion target, revenue/adjusted EBITDA growth, primary MD&A drivers) and note the next scheduled earnings date.
- **Forward P/E on guided/consensus EPS,** with the estimate-revision trend: a stock that fell hard after earnings cuts can still be expensive.

**PEG validity guard.** PEG and the PEG fair price (forward EPS × growth) are computed **only** for slow growers, stalwarts and fast growers with a normal, growing EPS base. For cyclical industries, negative or depressed EPS (latest FY below 75% of its multi-year peak), multi-year EPS CAGR ≤ 0, or forward EPS below the EPS of ~3 fiscal years ago, the scripts print `N/A — depressed/declining EPS (turnaround/cyclical; PEG fair-value invalid)` with the reason — never a number. Asset plays never use PEG. A plausible-looking "fair price" of a few dollars on a battered brand is exactly the error this guard exists to stop.

**Perfect-stock traits** (*One Up*, Ch. 8; `references/01-worldview.md`): dull or ridiculous name; dull, disagreeable or depressing business; spin-off; institutions don't own it and analysts don't follow it; rumours of toxic waste or mafia; a niche; people keep buying the product (drugs, soft drinks, razor blades); a user of technology rather than a maker; insiders buying; buybacks. More hits = more interesting, not automatically a buy.

**Stocks I'd avoid** (*One Up*, Ch. 9; `references/05-red-flags.md`): the hottest stock in the hottest industry; the "next" IBM/McDonald's/anything; diworsification; whisper stocks (great story, no earnings — wait for proof); the middleman with one big customer; the company with an exciting name in an unexciting business. Mark each **hit / not hit / unknown**.

## Step 5 — Verdict, and the sell discipline

- **Verdict: Buy / Hold / Sell research — with the ONE number that would flip it** and the date of the next check (next earnings date from the script).
- **Sell only on the category's story break** (table above; `references/06-buy-sell-and-portfolio.md`). Never sell because the price fell, and never sell a winner just because it rose — "pulling out the flowers and watering the weeds" (*One Up*, Ch. 17–18). Valuation far beyond what growth justifies (P/E ≫ growth for a stalwart or fast grower) is the one price-related reason, because the price now assumes a story that isn't true.
- **Rotation, not cash** (*One Up*, Ch. 16): Lynch rotates between companies — a stalwart that has made its 30–50% into a cheaper stalwart, a completed turnaround into a fresh one. A sell of a broken story at a loss is complete only with a **named stronger candidate** to buy instead; selling at a loss just to sit in cash is not the Lynch move. Cash is the residual only when nothing passes the story + price test (Ch. 5).
- **The loss itself is neither a reason to sell nor to hold.** Hand the verdict to `analyst-stocks`' seven-item sell gate; until it is complete the output is **RESEARCH NEEDED**, with no exit ticket, trim zone or limit price. Note: a mechanical "story-break → sell" rule tested FAIL on return in the ledger (H-045); the story test stays judgment, shown with its evidence.
- **Market timing is out** (*One Up*, Ch. 5; *Beating the Street*, Ch. 2): no verdict rests on a market forecast.

## Pre-delivery checklist

- [ ] `lynch_metrics.py` ran this session; output pasted; every number dated and sourced; MISSING items named.
- [ ] One category, from the name's own numbers, with the reason; re-classified if the story changed.
- [ ] PEG / fair price shown only where the guard allows; otherwise the N/A line and the category's own valuation.
- [ ] Chart colours mean something and are labelled: on an earnings chart the bars are green only when the figure is up vs a year ago, red when down, and the chart states what the colours mean — a decorative default colour is never used. The series is net income in dollars, never EPS per share — the series rule lives in stocks-report. (Dec 19, 2026, Den on the NKE chart: "I asked to show earnings, not the EPS", "if the earnings dropped why you show it green?")
- [ ] Two-minute story with the earnings driver and the 2–3 next-quarter check numbers.
- [ ] Every Chapter 13 number covered (auto or "manual: <filing>"); perfect-stock and avoid lists scored.
- [ ] Any sell: the category's story break with filed evidence, the turnaround case, the stronger replacement named — then `analyst-stocks`' sell gate. No price-only, chart-only, rating-only or options-level reason.
- [ ] Critic pass on every sell / buy / hold verdict before delivery: strongest keep / bull case on live filings, turnaround vs broken story for this category, and whether the verdict survives. When the verdict lands in an action table, its `Reason` is 2–3 plain-English sentences: what changed in the business, what Lynch would check or do for the category, and the strongest counter case and why it did or did not save the position — not stat fragments.
- [ ] No personal data in shared outputs (cost basis, share counts, account names) unless the output is private to the owner.

## References

| File | Contents |
|---|---|
| `references/lynch-framework.md` | Category checklists, general valuation rules, sell triggers, worked cyclical application |
| `references/01-worldview.md` | Amateur's edge, perfect-stock traits, diworsification |
| `references/02-six-categories.md` | Category table: expectation, holding period, sell rule |
| `references/03-story-and-two-minute-drill.md` | The story and what to re-check each quarter |
| `references/04-metrics-and-thresholds.md` | Every metric, the book's rule, how the script computes it |
| `references/05-red-flags.md` | Stocks I'd avoid |
| `references/06-buy-sell-and-portfolio.md` | When to buy/sell, rotation, portfolio size, cash |
| `references/article-index.md` | Chapter pointers and data sources |
| `references/portfolio-sources.md` | Where holdings come from (public copy is generic; the private copy holds the operator's locations) |
