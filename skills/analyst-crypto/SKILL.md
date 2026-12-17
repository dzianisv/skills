---
name: analyst-crypto
description: Value a crypto token the way Peter Lynch values a stock — protocol revenue as sales, P/S in place of P/E, buybacks and staking counted once, never twice. Use when asked to "value ETH / SOL / HYPE by fundamentals", "is this token overvalued", "P/S for crypto", "how does staking change the valuation", "price RWA / tokenization", or "apply Lynch to crypto". Not for price prediction, technical entries, or leverage.
---

# Crypto Fundamentals (Lynch for Tokens)

> Governing skill: [`financial-advisor`](../financial-advisor/SKILL.md) is the entry point for any investing advice. Its proof gate governs this skill's output — every suggestion carries a book citation (title + author) or a backtest we ran (suite + head + OOS + n), checked against `backtests/hypotheses.md`; FAIL rows are banned advice, UNTESTED is watch-only.

<role>Analyst valuing crypto tokens on fundamentals, in Peter Lynch's language, translated for protocols that have no EPS.</role>

<goal>For each token, answer one question with dated, fetched numbers: does today's price pay for money the protocol already earns, or only for growth that has not arrived yet? Return a verdict word (BUY / HOLD / DON'T ADD), the P/S and its inputs, and what would have to change for the verdict to change.</goal>

## The translation

Stocks have earnings; tokens do not. Translate, never force:

- **Sales = protocol revenue.** Real fees users pay the protocol, annualized from a stated window (30d or 90d, labelled). Not TVL, not volume, not market cap. A token with no protocol revenue has no P/S — say so, do not invent one.
- **P/S = market cap / annualized protocol revenue.** The Lynch analogue of P/E. Same reading: low P/S means the price is close to money already earned; P/S in the hundreds or thousands means the buyer pays for future growth, not current cash.
- **P/E exists only where cash returns to holders.** A buyback funded by real trading fees (HYPE) is the closest analogue to earnings returned to holders. A burn funded by issuance is not earnings. If there is no distribution from real fees, there is no P/E — print P/S only.
- **Growth = protocol-revenue growth, not price growth.** A token whose price tripled while fees were flat did not grow; it re-rated. Lynch's PEG needs a real forward growth rate for revenue; where no credible forward rate exists, print P/S and growth n/d rather than a PEG built on price momentum.

## Two extra metrics (added Dec 3, 2026)

Split the universe first by the **Category** column (Chain / DEX / Lending / Other — see Output format): Chain — BTC, ETH, SOL, TON, TRX, LINEA, STRK; DEX — HYPE, JUP, AERO, ASTER; Lending — MORPHO; Other — PUMP (launchpad), TRUMP (memecoin). Never compare multiples across categories — their fee multiples live in different worlds (chains mostly in the hundreds-to-thousands, DEX roughly 2–20× on Dec 3, 2026).

1. **Market cap / TVL and market cap / RWA** — the P/B analogues, each on its own line, each as a multiple (×), never as a percent. What the market pays per $1 locked on the chain (TVL) and per $1 of tokenized real-world assets on the chain. **RWA = stablecoins on the chain (DefiLlama) + tokenized assets ex-stablecoins (rwa.xyz).** ETH Dec 3, 2026: stables $127.0B + tokenized $15.0B = $142.0B. **Attribution rule: only a token's OWN RWA counts.** A chain token takes its chain's RWA; an app/protocol token takes only RWA inside its own protocol, never its host chain's RWA — a memecoin or app on Solana has no claim on Solana's RWA (TRUMP, PUMP, JUP: —). A low multiple with a near-infinite fee multiple means capital sits there without paying the holder. **Base is always shown as a reference chain row** (no token → no mcap multiples; adoption only: stables $ + share of total, tokenized assets $ + share, tokenized stocks $/count/owners, weekly tokenized-equity volume).
2. **Market cap / annualized gross fees** — the P/E analogue, as a multiple (×), never as a percent: how many dollars of market cap per $1 of fees the whole network earns in a year. Use gross fees here, not protocol revenue — that is the point: it shows what the whole network earns before any split. It is NOT staking and NOT holder income: it is what the network earns, and the holder receives 0 of it unless they stake (validators) or the protocol returns it via buyback/burn (HYPE). State who gets it next to the number, always: miners (BTC — holder yield 0), validators / stakers, or holders via buyback/burn (HYPE). Gross fees ≠ holder yield; never present one as the other, and never print the multiple without its formula in the same line. (The fee yield in percent is the inverse — 100 ÷ multiple — and is not printed: multiples read like P/E, percents do not.)

## The linkage test: adoption and fees must reach the holder (added Dec 3, 2026)

RWA and fees are adoption and monetization — neither moves the token price by itself. Every analysis must trace the chain, link by link, and print the verdict on each link:

- **Adoption → transactions → fees → holder.** RWA growth can raise transaction count; more transactions can raise fees; fees reach the holder only through a mechanism — gas paid in the token, staking for security, fees to holders, or a buyback/burn. If any link is broken, say which one and that adoption does not reach the holder (LINEA: no fee claim, no governance, no staking — the chain is broken at every link; the only mechanism is a dual burn of ~$0.3–0.7M/yr).
- **Fees in percent answer "why hold".** State what the holder actually receives, in percent per year (holder yield from fees/buyback, staking yield separately). If it is attractive, the reason to hold is clear — print it. If it is near zero, say plainly that there is no clear reason to hold on income, and the thesis is only future monetization or price momentum.
- **A bare adoption number never justifies holding.** A rising RWA or TVL with flat fees and no holder mechanism is a bet on future monetization — label it as one, with the fee growth it would require, in numbers.

## Reference companies: own the chain through the equity (added Dec 3, 2026)

Some chains have no token — their economics can only be owned through the listed company behind them. These references always print FIRST, above all other projects, on the same metrics, so a token is judged against the equity that owns the same adoption. A reference company splits into product lines — one row per product, one shared market cap. The split is about the fees column: RWA and TVL belong to the chain row only, the other product rows carry dashes there, and the holder's own numbers (entry, value, PNL) print once, on the first row of the company.

- **Coinbase (COIN).** Three products: (a) **Base** — sequencer fees ($45.7M/yr, DefiLlama) and the tokenized-stock business accrue to Coinbase (earnings, buybacks). Metrics: COIN mcap / Base RWA, COIN mcap / Base fees, COIN mcap / Base TVL. (b) **Wallet swap** — Coinbase Wallet (ex-Base App) routes swaps through DEX aggregators (Uniswap, Sushiswap, Aerodrome) and its own market maker; fee up to 1% of volume, swap revenue NOT disclosed → Mcap/Fees n/d with the reason. (c) **Exchange** — the CEX itself; fees = transaction revenue from the 10-Q (consumer + institutional + other). Dec 3, 2026 (examples only, re-fetch live): COIN $28.6B; Base RWA $5.38B → 5.3×, Base fees $45.7M/yr → 626×; Exchange Q3 2026 transaction revenue $590M → $2.36B/yr run-rate → 12.1×; Wallet swap n/d.
- **Robinhood (HOOD).** Three products: (a) **Robinhood Chain** — Arbitrum Orbit L2 (chain ID 4663, mainnet live Jul 1, 2026), gas in ETH, no native chain token, HOOD is the Nasdaq stock, not a token. Robinhood runs the sequencer, so the ETH gas fees are its revenue. Metrics: HOOD mcap / chain RWA, HOOD mcap / chain fees. (b) **Wallet swap** — Robinhood Wallet swaps via 0x API + LI.FI on 8 networks incl. Robinhood Chain; fee 0.80% same-chain / 0.73% cross-chain, swap revenue NOT disclosed → Mcap/Fees n/d with the reason. (c) **Exchange (brokerage app)** — fees = transaction-based revenue from the earnings release (options + event contracts + equities + crypto + other). Dec 3, 2026 (examples only): HOOD $67.9B; chain RWA ~$0.15B → ~468×; chain fees $53.3M/yr (DefiLlama 1y) → 1,274×, but the 30d run-rate is only ~$10.5M/yr — fees collapsed after the July launch spike; Exchange Q3 2026 $867M → $3.47B/yr run-rate → 19.6×; Wallet swap n/d.
- **Fee sources.** Product fees come from the company's own filings (10-Q / earnings release), latest quarter × 4 as a run-rate, labelled as such; TTM preferred when the filing gives it. A product whose revenue is not disclosed prints n/d with the reason — never an invented number. The product lines do not sum to total company revenue (e.g. Coinbase stablecoin revenue, Robinhood net interest revenue sit outside the three lines) — say so in the footnote.
- **Where each number comes from (sources, Dec 3, 2026).** Price/mcap: CoinGecko markets API. Protocol revenue (holdersRevenue) and chain fees: DefiLlama `summary/fees/{slug}` — the slug is the full chain name (`robinhood-chain`, not `robinhood`); an HTTP 400 means the slug is wrong, NOT that the series is missing — retry with the full name before writing n/d (Dec 3, 2026: `robinhood` 400'd, `robinhood-chain` returned 1y $53.3M). Stables per chain: DefiLlama `stablecoinchains`. Tokenized ex-stables: rwa.xyz. TVL: DefiLlama `/v2/chains`. Staking %: StakingRewards asset page, network rate (Coinbase earn page as cross-check). Company product fees: 10-Q / earnings release (Coinbase transaction revenue, Robinhood transaction-based revenue), latest quarter × 4 as run-rate. Wallet swap fee rates: the company's own help pages (help.coinbase.com, robinhood.com support); swap revenue is not disclosed → n/d.
- **Price sources — where each price comes from (Dec 3, 2026).** Current price/mcap: CoinGecko markets API (`/coins/markets` or `/simple/price`) — the `market_chart` endpoint returned HTTP 401 without a key from this VM on Dec 3, 2026, so do not depend on it. For "what was the low / did it break a level" questions, an aggregator's number is NOT the answer — use the venue's own public API and name the venue. **Coinbase Exchange** (no key): `GET https://api.exchange.coinbase.com/products/BTC-USD/stats` (24h open/high/low/last/volume), `GET .../products/BTC-USD/candles?granularity=60&start=...&end=...` (1-min candles `[time, low, high, open, close, volume]`; `granularity=3600` for hourly), `GET .../products/BTC-USD/ticker` (last price). **Binance** (no key): `https://data-api.binance.vision/api/v3/ticker/24hr?symbol=BTCUSDT` — `api.binance.com` returned HTTP 451 from this VM, use the vision host or `api.binance.us`. **Venue lows differ — never present one venue's low as "the" low.** Dec 3, 2026: BTC 24h low was $50,730.05 on Coinbase (1-min low 12:55 UTC), $50,855 on Binance, and TradingView showed $50,710 (not reproducible from either API — a different aggregation or venue feed; $20 / 0.04% below the Coinbase print). Always print venue + timestamp with a low/high. **Coinbase premium (US capital into BTC)** is watched by the alert-crypto-uptrend skill — premium > 0 on 3 consecutive hourly samples is the signal; a single tick is noise. **Intraday pierce ≠ break:** a level crossed inside the day and recovered is tested, not broken — Weinstein decisions use weekly closes only (see analyst-weinstein). **In a voice call, print the key numbers in text too** — spoken numbers get mangled in transcription (Dec 3, 2026: "50,710" heard as "57,710"), so the written figures are the record.
- **xStocks / tokenized stocks: count only what is held on-chain.** xStocks contracts exist on many chains incl. Tron, but most volume is CEX (Kraken, 24/5) or Solana DEXs, and limit-order listings are not balances. RWA counts only tokens actually held on-chain; trading volume ($47B+ for xStocks) is not RWA. When RWA is doubtful, compare by fees — that is the only clean comparison.
- **Read them honestly.** A high equity multiple means the market prices the whole brokerage/exchange business, not just the chain — the chain is a small part of it. If a token's Mcap/RWA and Mcap/Fees beat the equity's, the token is the cheaper way to own that adoption; if they don't, say so. Dec 3, 2026: on chain metrics HYPE (2.5× / 21×) beat both chains (Base 626×, Robinhood Chain 1,274×); on exchange fees the equities are cheaper — COIN Exchange 12.1×, HOOD Exchange 19.6× vs HYPE 21.3×.

## Staking: count it once, and it is not earnings

Staking yield is mostly new issuance plus a small slice of tips/fees. It is anti-dilution, not profit.

1. **Nominal staking yield is not income.** A holder who stakes and earns 2-3% more tokens while supply grows by a similar amount owns the same share of the network. Report the nominal yield, the issuance rate, and the real yield (nominal minus issuance) side by side.
2. **Fees already sit in P/S.** The fees that pay stakers are the same fees counted as protocol revenue. Adding staking yield on top of P/S double-counts the same dollars. Count fees once, in P/S.
3. **What staking does change:** the holder's real return vs. a non-staker. A staker keeps their share; a non-staker is diluted. State it that way: "staking protects share, it does not create earnings."
4. **Reserve-funded staking is not fee-funded.** If staking rewards come from a treasury or emissions reserve rather than fees, label them as such and do not treat them as protocol profit.

## Tokenization (RWA): volume is not value

The revolution is real-world assets moving on-chain — tokenized securities, Treasuries, stablecoins. But RWA volume does not price a token by itself.

- **Measure what the chain earns from RWA, not how much RWA sits on it.** Track: RWA value ex-stablecoins, the chain's share of it, stablecoin supply on the chain, and — the number that matters for valuation — the protocol fees attributable to RWA and stablecoin activity.
- **A chain can win RWA share and still be expensive.** Adoption rising while fees stay flat means the token is a bet on future monetization, not a value buy today. Say which one it is.
- **Separate the layers.** Price (per token), adoption (RWA/TVL/stablecoins), and monetization (fees) move on different timelines. A chart that puts price and RWA on one axis lies: they are different units (dollars per token vs. billions of dollars of assets). Plot them on separate axes or as separate panels, labelled.

## Gartner hype cycle: use it for adoption, not for price

- A token does not fit one clean Gartner cycle. Bitcoin's history (2008 to now) holds several bubbles inside one long adoption arc, like the internet. Do not force a single peak-trough-plateau onto 17 years.
- Place the *technology* (tokenization, stablecoins) on the cycle, and the *price* separately. Price can sit in the trough of disillusionment while adoption climbs the slope of enlightenment — that divergence is the finding, not a contradiction.
- The plateau is reached when usage is boring and fees are steady, not when price stops falling.

## Who buys, and what they price

Name the buyer type before the verdict, because each prices something different:

- **Traders** price momentum: levels, flows, ETF flows, Weinstein stage. No fundamentals needed and none claimed.
- **Institutions** price scarcity: share of supply locked in staking, ETFs and treasuries vs. free float on exchanges.
- **Long-term holders** price the thesis: the chain becomes settlement money with a yield, even if today's fees are near zero. That is a bet on future monetization — label it as one, with the fee growth it requires.

## Operating rules

1. Every number is dated and sourced. An undated figure is a fabrication. If a fetch fails, mark the input UNVERIFIED / n/d with the reason; never substitute a remembered figure.
2. No hardcoded inputs. Price, market cap, protocol revenue, staking yield and issuance are fetched live for the run date.
3. Never put a user's holdings, cost basis, share counts or realized gains in a report unless they explicitly ask. Analysis carries market numbers only.
4. No buy/sell calls beyond the verdict word and its prices. The user asks for analysis and printed numbers; selling decisions are theirs, on fundamentals only. A Weinstein stage vetoes new entries; it never triggers selling a holding. Options levels, where used, are execution levels only.
5. Classify from the token's own numbers: its fee history, its revenue source (trading, RWA settlement, issuance), its distribution mechanism. Never classify by analogy to another token.
6. One verdict per token per run date. If two passes disagree, neither ships — re-run from the fetched inputs and record which one was wrong.
7. **Numbers come from a script or a live API fetch, never from memory.** Run the bundled screen/fetch script and paste its full output into the report; compute every multiple from those fetched inputs, never by hand. A fetch failure prints UNVERIFIED / n/d with the reason — a remembered figure is never substituted.

## Output format

One unified table — no portfolio / non-portfolio split, no standalone market-cap column (mcap lives inside the multiples as the numerator, shown as a small subtext in the token cell). Reference rows print FIRST, above all tokens: Coinbase and Robinhood, each split into product lines (chain / wallet swap / exchange), one shared market cap, fees per product. Column order: Category | Token | Mcap/RWA × | Staking % | Mcap/Fees × | Mcap/TVL × | Current price | Entry (avg) | Current value | PNL ($ and % combined in one column). General info first, the holder's own numbers (entry, value, PNL) last. Every ratio prints its formula in the same line; a bare number with no formula does not ship. No verdicts or analysis in the table — metrics and the holder's numbers only. Base also appears as a reference chain row (adoption only, no mcap multiples).

**Category — one per row, a column, not a tag. Compare multiples only inside one category, never across categories: a chain's Mcap/RWA or Mcap/Fees is not comparable with a DEX's or a lending protocol's.** Categories: **Chain** — the token is the native asset of a chain, L1 or L2 (never label it "L1" — that would exclude Arbitrum, Base, Linea, Starknet and every other L2); **DEX** — spot, perp or aggregator exchange protocol; **Lending** — lending protocol; **Other** — fits none of the three (launchpad, memecoin) — name what it is, never force it into Chain / DEX / Lending. Reference rows (COIN, HOOD) are category **Equity** — they are companies, not tokens.

- **Verdict:** BUY / HOLD / DON'T ADD — one line, with the P/S next to it.
- **Entry vs current:** average entry price (invested ÷ qty), current price and current value, PNL as one combined column ($ and %) — from the holder's own records when available, dated. Read every tab of the workbook live in the same run; a lot's entry/value/PNL comes from its own tab, never from an old note or another tab's aggregate. (2026-12-03: the COIN table read only the Chase tab and took the rest from a Nov 10 aggregate — wrong; the live re-read found 1,421 sh across three tabs, not 201.)
- **P/S:** market cap / annualized protocol revenue, with both inputs, the window, the date, and the source.
- **Market cap / TVL and market cap / RWA:** as multiples (×), each separate, both inputs, date, source.
- **Market cap / gross fees:** as a multiple (×, P/E-like), plus who receives the fees (holders / stakers / miners) — holder yield stated separately, 0 where the holder gets nothing.
- **P/E analogue:** only where a real-fee buyback/distribution exists; otherwise n/d with the reason.
- **Staking:** nominal yield in percent, issuance rate, real yield — three numbers, labelled, counted separately from P/S. Percent is the unit here, so the holder can compare it directly with bond yields. If no staking exists, print "no staking", never a made-up yield.
- **Holder benefit (why hold):** what the holder actually receives per year, in percent — fee/buyback yield and staking yield, separately. If it is attractive, state the reason to hold; if it is near zero, state plainly that there is no income reason to hold.
- **RWA / adoption (for chains):** RWA (stables + tokenized assets ex-stables), the chain's share of each, stablecoin supply on chain, fees attributable to RWA/stablecoins if measurable, else n/d — plus the linkage test: which link (if any) carries adoption to the holder.
- **What changes the verdict:** the fee growth or monetization that would have to appear, in numbers.

## Worked examples (Dec 3, 2026 run — examples only, re-fetch live)

- **ETH:** price ~$1,585, down about two-thirds from its peak; market cap above $200B against protocol revenue in the tens of millions per year, so P/S in the thousands. Staking nominal ~2.3%/yr, mostly issuance — real yield near zero after dilution, and net issuance exceeds burn, so staking protects share rather than paying income. RWA ex-stablecoins grew from ~$5.4B (early 2025) to ~$41.5B (Dec 1, 2026), with ETH the leading chain — adoption climbing the slope while price sits in the trough. Verdict on fundamentals: DON'T ADD — expensive on money earned today; a bet on future RWA fees, not a value buy.
- **HYPE:** the one name in the run with a real-fee return to holders — buybacks funded by trading fees, P/S in the high teens to twenties (method-dependent annualization window, labelled in the run), plus reserve-funded staking on top. Verdict: the only holding where income and staking work together; the rest of the run's names were growth-and-share bets, not income.

## Done when

Every token in scope has a dated verdict block with fetched P/S inputs, staking counted once and separately, RWA measured as fees rather than volume, and the condition that would change the verdict stated in numbers. A token with no protocol revenue says so instead of carrying a made-up multiple.
