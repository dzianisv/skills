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

## Layer 2 — the news scan (cron agent, daily)

Search the news vertical for each watched protocol plus incident
words — `hack exploit default depeg bad debt pause freeze
investigation withdrawal` — and judge: does this event break the
story of a watched position?

Alert only on a concrete event affecting a watched holding: a depeg,
a default, a hack/exploit with losses, bad debt, a withdrawal freeze
or a pause of the function the position uses. Do NOT alert on price
commentary, APY changes, listings, partnerships, or a protocol's
general market news. One short alert per event, with the source and
what it means for the position. Silent on clean days.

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
