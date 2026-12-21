---
name: crypto-portfolio-sentry
description: Daily broken-story watch for DeFi yield positions — depegs, NAV drops, vault share-price haircuts, bad debt, hacks, and withdrawal freezes. Use when asked to "watch my DeFi positions", "did this vault break", "check syrupUSDC / Morpho / Save health", or "run the crypto portfolio sentry". Not for stock analysis or placing trades.
---

# crypto-portfolio-sentry

Crypto Portfolio Sentry — watches DeFi positions for anomalies: depegs, collateral problems, broken-story news, pool/vault health — and alerts.

Daily broken-story watch for DeFi yield positions. A position's story is
the claim its yield rests on: the stablecoin stays pegged, the vault's
share price only goes up, the lender's collateral covers the loans.
When that claim breaks — depeg, bad debt, default, hack, withdrawal
freeze — the yield is not worth the risk, and the owner hears about it
the same day.

Privacy: this skill lives in a public repo. Never write wallet labels
paired with deposit amounts, wallet addresses, personal names, portfolio
totals, or sheet URLs into it. Addresses and labels come from the
command line or the cron body at run time.

Two layers, both daily:

1. **Quantitative (the script).** Pegs and NAVs from public APIs.
   Deterministic, no judgment. `scripts/watch.py` is the only alerter
   for this half.
2. **News scan (the agent).** Live headlines per protocol, judged
   against the story. The cron body carries the owner's position list
   (never in this skill).

## History audit output (always)

**Realized vs unrealized, per-protocol attribution (strict):**

- Always separate **realized yield (in-kind tokens and USD)** from **unrealized spot price moves**. If the underlying token was withdrawn and kept or re-staked without being sold, never report a later token price drop as a realized vault loss.
- Attribute PnL **per protocol / per transaction leg**. Never lump a separate wrapper/AMM trade (e.g., a PT/YT swap), perp margin, or bridge fee into the underlying vault's PnL.
- Never headline a combined loss figure without first showing the realized vault yield separately from unrealized spot moves and side trades.

## Pre-entry / roll sanity gate

Before signing any entry into or roll of a yield pool or a PT/YT fixed-rate AMM:

- **PT / fixed-yield protocols (e.g., Pendle, FIVA):** verify `PT received > USD value of collateral sent`, measured *after* slippage and fees. If `PT received < USD value sent` (negative implied APY, i.e. buying PT above par in a thin AMM), **abort** — that locks in a guaranteed loss at maturity.
- **Slippage cap:** never enter or roll a yield pool if entry/roll slippage exceeds `0.5%` (or about one month of expected yield).

## Watchlist (protocols, not positions)

| Asset | Story that must hold | What breaks it |
|---|---|---|
| Maple syrupUSDC | Overcollateralized institutional loans, collateral covers book | Borrower default, collateral shortfall, self-lending, withdrawal queue freeze |
| Fluid fUSDT | Overcollateralized lending, clean oracles | Bad debt, oracle failure, exploit, DEX/lending pause |
| Morpho vaults (v1 and v2) | Vault share price only rises; underlying markets liquidate cleanly | Share price drop (bad debt), market failure, withdrawable assets = 0 |
| Ethena sUSDe | sUSDe tracks $1 + yield | Depeg, reserve shortfall |
| Lido stETH | stETH tracks ETH 1:1 | stETH/ETH ratio < 0.98 |
| Reserve eUSD (Electronic Dollar) | eUSD tracks $1 | Depeg |
| Hyperliquid HLP vault | Vault equity only rises when market-making and liquidations are profitable | Equity down >2% in a day (vault took losses) |
| Save / Solend cUSDC | cToken exchange rate only rises; reserves liquid | Rate drop, bad debt, withdrawal freeze |
| Storm SLP (USDT/TON) | Vault rate only rises net of trader P&L | Rate drop, vault pause |
| DeDust / Coffee LP (TON) | Pool fees accrue, LP redeemable | Pool drain, depeg of a pool leg |
| Fragmetric fragSOL | Redemption rate (SOL/fragSOL) only rises | Rate drop, exit-queue freeze |
| Veranta jUSDC (junior tranche) | Junior tranche absorbs losses first, yield compensates | Tranche writedown, withdrawal freeze |
| AsterDEX / Lighter perps | Margin + liquidation price as shown in-app | Liquidation — in-app only, no keyless read |
| cbBTC | Wrapped BTC tracks BTC 1:1, Coinbase custody | cbBTC/BTC depeg, custody freeze |
| USDC / USDT | Pegged to $1 | Outside $0.98–$1.02 |

Collateral behind the loans (BTC, ETH, XRP for Maple) matters only
through the story: a price crash is not a break by itself —
overcollateralized loans are built to survive it. A collateral
*depeg* or a liquidation failure is.

Position status, wallet labels, and invested amounts are run-time
inputs. Re-verify live before quoting. A withdrawal request sent from
the wrong chain queues nothing — confirm the request landed on the
chain that holds the position.

## Layer 1 — the script

```bash
python3 scripts/watch.py [--state PATH] [--test-notify] [--hlp WALLET:VAULT] [--morpho CHAIN:VAULT]
```

`--hlp WALLET:VAULT` is repeatable — one per wallet/vault pair.
`--morpho CHAIN:VAULT` is repeatable. Wallet and vault addresses come
from the command line only and are never hardcoded in the skill.

### API calls

CoinGecko, keyless:

```
GET https://api.coingecko.com/api/v3/simple/price?ids=syrupusdc,ethena-staked-usde,lido-staked-ether,ethereum,usd-coin,tether,electronic-usd&vs_currencies=usd
```

eUSD is Reserve Protocol Electronic Dollar, CoinGecko id
`electronic-usd` (the `eusd` id is an unrelated microcap — never use
it). Contract on Base: `0xCfA3Ef56d303AE4fAabA0592388F19d7C3399FB4`.
Lybra eUSD is a different token. No live price = UNPRICED.

Morpho vault share price, keyless REST (GraphQL retires 2027-01-31
and the v1 lookup misses v2 vaults):

```
GET https://api.morpho.org/v0/vaults-v1/{chain_id}:{address}/state
GET https://api.morpho.org/v1/vaults-v2/{chain_id}:{address}/state
share price = share_price_ray / 1e27
```

Try v1 first; on 404 try v2. Print `withdrawable_assets`. Utilization
comes from each allocated Blue market:

```
GET https://api.morpho.org/v0/vaults-v1/{chain_id}:{address}/allocations
GET https://api.morpho.org/v0/blue/markets/{chain_id}:{market_id}/state
utilization = total_borrow_assets / total_supply_assets
```

Hyperliquid HLP vault equity + APR, keyless:

```
POST https://api.hyperliquid.xyz/info
{"type": "userVaultEquities", "user": "<wallet>"}
POST https://api.hyperliquid.xyz/info
{"type": "vaultDetails", "vaultAddress": "<vault>"}
```

3-month T-bill benchmark (Case A / yield vs cash): Treasury.gov daily
yield curve CSV, `3 Mo` column. Do not use FRED `DGS3MO`.

```
python3 ../analyst-crypto/scripts/tbill.py
```

### Thresholds

- USDC / USDT / eUSD outside **$0.98–$1.02** → ALERT (depeg).
- syrupUSDC / sUSDe down **>2% vs yesterday** → ALERT (NAV impairment).
- stETH/ETH ratio **< 0.98** → ALERT (stETH depeg; never judge stETH
  by its USD price — ETH moves).
- Morpho vault share price down **>1% vs yesterday** → ALERT
  (vault took bad debt / a haircut).
- Hyperliquid HLP vault equity down **>2% vs yesterday** → ALERT.
  HLP **APR is PRINTED, never alerted**.
- Morpho market utilization **>90%** is PRINTED, never alerted.
- Never alert on a position's own size: withdrawals are the owner's
  action. Only the share price is protocol-side.

### State and alerting

State: `~/.cache/crypto-portfolio-sentry/state.json`.

The script is the only alerter for layer 1. On ALERT it sends a
Telegram message itself via `notify_cmd + [chat_id, text]`. With no
`chat_id` it prints TELEGRAM PENDING. Exit 0 on a good price read
(even with alerts), 1 if the price fetch fails. A failed Morpho fetch
is non-fatal.

### scripts/discover.py

```bash
python3 scripts/discover.py <wallet> [<wallet> ...] [--chain ethereum|base|all]
```

Lists live Morpho v1 **and** v2 vault positions for the given wallets
via REST. Addresses come from the command line only.

### Maple credit check (scripts/maple_check.py)

```bash
python3 scripts/maple_check.py [--state PATH] [--backtest]
```

Daily loan-book health for the syrup pools. Keyless GraphQL, stdlib
only, print-only WARN lines.

```
POST https://api.maple.finance/v2/graphql
{ syrupGlobals { collateralRatio collateralValue loansValue apy
                 aumTimeSeries(range: WEEK) { loansUsd collateralUsd } } }
```

Thresholds (all WARN, never auto-alert): collateralRatio < 150%;
series ratio down >3pp in 7 days; series loansUsd down >10% in 7 days;
syrupUSDC NAV up <0.05% in 7 days while apy >4%.

## Unified listing (scripts/positions.py)

```bash
python3 scripts/positions.py --evm <addr> [--evm ...] \
                             --ton <addr> [--ton ...] \
                             --sol <addr> [--sol ...] \
                             [--label <addr>:<name> ...] \
                             [--deposit-cache PATH] [--refresh-deposits]
```

Addresses come from the command line only and are never hardcoded.
`--label` is a short display name supplied at run time.

### Total invested — one uniform rule

Total invested = the sum of the underlying tokens the wallet actually
sent INTO the protocol, read from transaction history. n/d is a last
resort, with a one-line reason.

- **EVM vault/receipt tokens:** one tokentx scan per wallet via
  Routescan's keyless Etherscan-compatible API on Ethereum
  (`https://api.routescan.io/v2/network/mainnet/evm/1/etherscan/api`).
  Blockscout (`eth.blockscout.com`) returns HTTP 403 from this
  environment — do not call it. Base / Arbitrum / Optimism tokentx is
  not on Routescan; Morpho invested uses Morpho REST
  `.../users/{user}/position/activity`.
- **Solana:** `getSignaturesForAddress` + `getTransaction`.
- **TON:** TonAPI jetton transfer history.
- **Wallet stables:** invested = current balance.
- **Hyperliquid HLP / spot / perps:** protocol API.
- **Merkl rewards:** $0.00 invested.

Dead discovery sources — do not call:

- Rabby `api.rabby.io/v1/user/token_list` returns `[]`.
- Keyless Zerion returns HTTP 402. Zerion needs `ZERION_API_KEY`; this
  skill does not ship a keyless Zerion path.

### Pricing

Receipt / LST tokens price at live redemption/NAV, never par, never
1× underlying. ERC-4626: on-chain `convertToAssets`. Save/Solend:
`cTokenExchangeRate` from `https://api.save.finance/v1/reserves?scope=all&deployment=production`
(the old `api.solend.fi` host still answers; prefer Save). fragSOL:
Fragmetric fund-account rate. Jupiter Price **v2** is HTTP 404; Solana
spot prices use Jupiter Price **v3**:

```
GET https://lite-api.jup.ag/price/v3?ids=<mint>[,<mint>...]
```

Fallback: DefiLlama coins by mint. Rate unreadable → UNPRICED.

### Lending TVL cross-check

DefiLlama yields TVL on Save USDC reports **available cash**, not
total deposits. Always cross-check:

```
GET https://api.save.finance/v1/reserves?scope=all&deployment=production
deposits = availableAmount + borrowedAmountWads/1e18
GET https://api.kamino.finance/kamino-market
GET https://api.kamino.finance/kamino-market/{lendingMarket}/reserves/metrics?env=mainnet-beta
```

Print DefiLlama TVL, Save total deposits, Save available cash, and
Kamino USDC supply side by side. A capacity or safety score that uses
DefiLlama TVL alone is wrong.

### Live shares (Save / Solend)

The obligation `depositedAmount` field is untrusted. Live shares come
from the obligation's tx history (cToken minted − burned). If history
cannot be fetched, the row is unpriced — never fall back to
`depositedAmount`.

### Yield column

Current APR only where a protocol exposes it keyless. Morpho vault APY:
REST `apy-averages` when present, else n/d. Split headline APY into
base rate + incentives. Compare annualized yield to the live 3-month
T-bill from Treasury.gov.

**Live net APY rule (vault yields).** Never quote a DeFiLlama pool APY (`yields.llama.fi`, `defillama.com/yields/pool/...`) alone as a vault's actual yield. DeFiLlama can report a gross, lagged, or market-level rate and does not show curator/performance fees. Before citing or recommending any vault or lending pool, pull the live **net APY after curator/performance fees** from the protocol's own API or app, matched by chain + contract address (not by symbol — several vaults can share one symbol):

- Morpho vaults: `POST https://api.morpho.org/graphql` → v1 `vaults { state { apy netApy fee } }`, v2 `vaultV2s { apy netApy performanceFee }`. `apy` is gross; `netApy` is after the curator/performance fee. Quote `netApy` and the fee. (GraphQL is deprecated, removal 2027-01-31; REST `/v0/vaults-v1|vaults-v2/{chainId}:{address}` gives the fee (`fee_wad` / `performance_fee_wad`), and REST `apy-averages` is a trailing average that is not the spot net rate — never present it as live net APY.)
- Fluid, Aave, Kamino, Maple, Euler, Beefy and others: the protocol's own app/API net supply rate after any vault/performance fee (e.g. Beefy `/apy/breakdown` shows `beefyPerformanceFee`).
- DeFiLlama is fine for discovery, 30-day history, and TVL context — never as the quoted vault yield.

In every yield comparison, show **curator/performance fee** and **live net APY** side by side, with source and fetch time. If DeFiLlama's figure differs from the protocol's net rate, flag the gap and use the protocol's net rate. If the protocol net rate cannot be fetched, print `[UNAVAILABLE]` / `[VERIFY LIVE]` — do not fall back to DeFiLlama.

### Risk column

Print a flag only when a live check fires or a documented structural
risk applies. ERC-4626: if `maxWithdraw(wallet)` is 0 while balance > 0,
print `NO INSTANT REDEEM`. Name wallet + chain on every zero.

### Accounting rules

- Every external figure carries source + date; >7 days = STALE.
- Yield comparisons are annualized.
- Aggregates are recomputed from rows at delivery.
- Token units are not USD until multiplied by a dated price.
- A value diff is a price diff only if the live balance matches.
- Check user flows before attributing a snapshot difference.

## Layer 2 — the news scan

```bash
python3 scripts/news.py [--hours 720]
```

Sources: Google News RSS per protocol, CoinTelegraph RSS, Protos RSS,
DefiLlama hacks feed. The script surfaces; the agent decides. One short
alert per event. Silent on clean days.

## Manual checks

1. Receipt-token secondary-market price — confirm the pool exists and
   has real TVL.
2. Maple withdrawal queue — only after a withdrawal request on the
   chain that holds the position.
3. Aave / Uniswap v3 positions — DeBank profile; manual NPM reads.
4. eUSD peg — Reserve app / CoinGecko `electronic-usd`.

## Known gaps

- AsterDEX / Lighter — in-app only.
- Blockscout is 403; Base/Arbitrum/Optimism tokentx has no keyless
  Routescan route. Morpho history uses Morpho REST activity.
- Rabby returns `[]`. Keyless Zerion returns 402.
- DeBank misprices receipt tokens and is EVM-only.
- Morpho GraphQL is deprecated; use REST v1 and v2.
- News judgment is the agent's.

## Done when

A daily run prints peg/NAV/share-price status from live APIs, Morpho
reads use REST (v1 and v2), Save TVL is cross-checked against
`api.save.finance`, no Blockscout/Rabby/keyless-Zerion call is made,
and no personal wallet label, deposit amount, wallet address, or sheet
URL appears in the skill or its committed output.
