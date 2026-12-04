# story-watch

Daily broken-story watch for DeFi yield positions. A position's story is
the claim its yield rests on: the stablecoin stays pegged, the vault's
share price only goes up, the lender's collateral covers the loans.
When that claim breaks — depeg, bad debt, default, hack, withdrawal
freeze — the yield is not worth the risk, and the owner hears about it
the same day.

Two layers, both daily:

1. **Quantitative (the script).** Pegs and NAVs from public APIs.
   Deterministic, no judgment. `scripts/watch.py` is the only alerter
   for this half.
2. **News scan (the agent).** Live headlines per protocol, judged
   against the story. The cron body carries the owner's position list
   (never in this skill — private numbers stay out of the public repo).

## Watchlist (protocols, not positions)

| Asset | Story that must hold | What breaks it |
|---|---|---|
| Maple syrupUSDC | Overcollateralized institutional loans, collateral covers book | Borrower default, collateral shortfall, self-lending, withdrawal queue freeze |
| Fluid fUSDT | Overcollateralized lending, clean oracles | Bad debt, oracle failure, exploit, DEX/lending pause |
| Morpho exmUSDC vault (Base) | Vault share price only rises; underlying markets liquidate cleanly | Share price drop (bad debt), market failure |
| Ethena sUSDe | sUSDe tracks $1 + yield | Depeg, reserve shortfall |
| Lido stETH | stETH tracks ETH 1:1 | stETH/ETH ratio < 0.98 |
| Lybra eUSD | eUSD tracks $1 | Depeg |
| USDC / USDT | Pegged to $1 | Outside $0.98–$1.02 |

Collateral behind the loans (BTC, ETH, XRP for Maple) matters only
through the story: a price crash is not a break by itself —
overcollateralized loans are built to survive it. A collateral
*depeg* or a liquidation failure is.

## Layer 1 — the script

```bash
python3 scripts/watch.py [--state PATH] [--test-notify]
```

### API calls

CoinGecko, keyless:

```
GET https://api.coingecko.com/api/v3/simple/price?ids=syrupusdc,ethena-staked-usde,lido-staked-ether,ethereum,usd-coin,tether,eusd,lybra-finance-eusd,e-usd&vs_currencies=usd
```

Morpho vault share price, keyless GraphQL (retires 2027-01-31;
replacement: `GET https://api.morpho.org/v0/vaults-v1/{chain_id}:{address}/state`):

```
POST https://api.morpho.org/graphql
{"query": "query { vaultByAddress(address: \"0x23479229e52Ab6aaD312D0B03DF9F33B46753B5e\", chainId: 8453) { state { totalAssets totalSupply } } }"}
share price = totalAssets/1e6 / (totalSupply/1e18)
```

### Thresholds

- USDC / USDT / eUSD outside **$0.98–$1.02** → ALERT (depeg).
- syrupUSDC / sUSDe down **>2% vs yesterday** → ALERT (NAV impairment).
- stETH/ETH ratio **< 0.98** → ALERT (stETH depeg; never judge stETH
  by its USD price — ETH moves).
- Morpho vault share price down **>1% vs yesterday** → ALERT
  (vault took bad debt / a haircut).
- Never alert on a position's own size: withdrawals are the owner's
  action. Only the share price is protocol-side.

### State and alerting

State: `~/.cache/story-watch/state.json` — yesterday's prices (the
baseline), the vault share price, per-check `alerted` flags (one alert
per episode; the flag clears when the check passes again), `chat_id`
and `notify_cmd`.

The script is the only alerter for layer 1. On ALERT it sends a
Telegram message itself via `notify_cmd + [chat_id, text]`. With no
`chat_id` it prints TELEGRAM PENDING and nothing is sent; the cron
delivers the alert in chat instead. Exit 0 on a good price read (even
with alerts), 1 if the price fetch fails — a failed fetch never
touches state. A failed Morpho fetch is non-fatal (MORPHO ERROR,
prices still stand).

## Layer 2 — the news scan (script surfaces, agent judges)

The news feed is not "search the web". It is these exact sources,
in this order. `scripts/news.py` fetches all of them and prints the
items that smell like a broken story; the agent then reads the
matches and decides.

### Sources (all keyless, verified by fetching 2026-12-04)

1. **Google News RSS** — one search URL per protocol (primary feed):
   `https://news.google.com/rss/search?q=<query>&hl=en-US&gl=US&ceid=US:en`
   - Maple: `Maple Finance OR syrupUSDC`
   - Fluid: `Fluid protocol OR fUSDT OR Fluid DEX`
   - Morpho: `Morpho DeFi OR Morpho Labs`
   - Ethena: `Ethena OR sUSDe`
   - Lido: `Lido stETH OR Lido Finance`
   - Lybra: `Lybra OR eUSD stablecoin`
   Note: Google News RSS rate-limits bursts (429 on one feed during
   testing) — the script tolerates single-feed failures.
2. **CoinTelegraph RSS**: `https://cointelegraph.com/rss`
3. **Protos RSS**: `https://protos.com/feed/` — Protos broke the Maple
   self-lending and Resolv stories; check it first when the others
   are quiet.
4. **browser.search, news vertical** — for anything the RSS feeds
   miss, and for CoinDesk coverage. Exact queries: `Maple Finance
   syrupUSDC default`, `Fluid protocol bad debt`, `Morpho bad debt
   exploit`, `Ethena sUSDe depeg`, `Lido stETH depeg`,
   `Lybra eUSD depeg`. CoinDesk RSS is NOT fetchable by script (429 /
   Vercel checkpoint) — use browser.search for it.
5. **Protocol X accounts via social.search** (official incident posts):
   `@maplefinance`, `@0xfluid`, `@MorphoLabs`, `@ethena_labs`,
   `@LidoFinance`. Check these when an RSS item is vague — the
   protocol's own post settles whether withdrawals or lending are
   actually affected.

### scripts/news.py

```bash
python3 scripts/news.py [--hours 24]
```

Fetches every feed above, keeps items from the last `--hours` hours
(default 24), and prints the ones whose title/description contains
an incident word: hack, exploit, default, depeg, bad debt, pause,
freeze, investigation, withdrawal, liquidation, insolvency, breach,
attack, vulnerability, halt, suspend, shortfall, loss. For the
general feeds (CoinTelegraph, Protos) the item must also name a
watched protocol. Output is one line per candidate:
`[feed] date — title — link`. Exit 0 unless every feed failed.
Verified 2026-12-04: with `--hours 720` it surfaced the real Fluid
DEX pause stories (Nov 26–29) and nothing else.

### Judgment — alert vs no alert

The script surfaces; the agent decides. Concrete examples:

ALERT (concrete event breaking a watched story):
- "Maple borrower X defaults on $Y of syrupUSDC loans"
- "syrupUSDC depegs / NAV falls", "Fluid takes $Xm bad debt",
  "Fluid pauses withdrawals / lending", "sUSDe depegs",
  "stETH/ETH breaks below 0.98", "Morpho market exploited",
  "Ethena reserves short", "Lybra eUSD loses peg".

NO ALERT (noise — read it, do not send it):
- "Maple launches a new pool", "Fluid APY rises/falls",
  "Ethena partners with X", "Lido TVL grows", "syrupUSDC supply up",
  price commentary, listings, conference talk.
- A headline that only mentions a hack *near* a protocol ("Ethena
  drops amid hack") without the protocol itself being hit — verify
  before alerting.

One short alert per event, with the source link and what it means
for the position. Silent on clean days.

## Known gaps (do not paper over)

- DeBank misprices receipt tokens (sUSDe at $1.00 vs $1.26 live,
  syrupUSDC at $1.00 vs $1.19 live) — never use DeBank for NAVs.
- eUSD has no CoinGecko listing (the "eusd" id is an unrelated
  microcap — never use it; it once printed $0.00001 and faked a
  depeg). The script does not check eUSD's peg; the news scan covers
  it until a contract-based price source is wired in.
- Morpho GraphQL retires 2027-01-31 — move the vault check to the
  REST `/state` endpoint before then.
- News judgment is the agent's; the script cannot catch a story that
  breaks without moving a price yet.
