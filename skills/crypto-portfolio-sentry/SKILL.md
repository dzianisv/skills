# crypto-portfolio-sentry

Crypto Portfolio Sentry (DeFiAlert) — watches the user's DeFi positions for anomalies: depegs, collateral problems, broken-story news, pool/vault health — and alerts.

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

This skill is the book of record for three jobs:

1. **Live snapshot** — what is held now (`scripts/positions.py`, plus
   the discovery and cross-check rules below).
2. **Monitoring** — the daily broken-story watch (`scripts/watch.py`,
   `scripts/news.py`).
3. **History audit** — realized yield (`scripts/history_audit.py`).

`defi-portfolio-manager` is the weekly decision layer (assess, research,
tickets). It does not keep its own book. It reads the live snapshot
and the realized-yield history from this skill. It does not read
`crypto-portfolio` or `defi-pnl` — those are folded here.

## Live snapshot

A snapshot answers "what is in the wallets now". It is not the history
audit and not a rebalance. One row per position:

`Wallet, Protocol, Type, Pool, Asset, Balance, USD Value, Note`

**Completeness and valuation are different jobs.** DeBank's browser
profile is the widest EVM position list. Per-venue APIs own the
number. Zerion is the automated cross-check, not the primary list.

| Chain / venue | Completeness | Valuation |
|---|---|---|
| EVM protocols | DeBank in the browser: `https://debank.com/profile/<address>` (claude-in-chrome / chrome-use). Never `api.debank.com`. | The protocol's own NAV (ERC-4626 `convertToAssets`, Morpho assets, Solend `cTokenExchangeRate`, and so on). A DeBank or Rabby price is never a receipt-token NAV — DeBank has printed sUSDe at $1.00 against a $1.26 redemption and syrupUSDC at $1.00 against $1.19. |
| Anything the registry misses | Same DeBank read. A protocol on DeBank and absent from `positions.py` / Zerion is a coverage gap. Name it. Do not drop it. Standing example: Lighter. | Per-venue API if one exists; otherwise the row stays, value unknown, with the reason. |
| Solana | Zerion, plus `positions.py` (both token programs, Solend obligations, fragSOL, jlUSDS). DeBank's Solana coverage is partial. | Jupiter `https://lite-api.jup.ag/price/v3?ids=<mints>` (`usdPrice`) only for tokens Zerion left unpriced. fragSOL and Solend still price at their redemption rates in `positions.py`, never at 1×. |
| TON | swap.coffee `GET https://backend.swap.coffee/v1/ton/wallet/<addr>/balance` and `GET https://tokens.swap.coffee/api/v3/accounts/<addr>/jettons` (~1 req/s). DeBank has no TON. Receipt jettons are the position list. | Cross-check every jetton price with TonAPI. Divergence over 5% → TonAPI wins and the note says so. Storm SLP still prefers the Storm vault rate. |
| Hyperliquid | DeBank lists it. Zerion does not see it. | HL info API only. Perp marks and vault equity. Spot: `l2Book` on `@<pair index>` from `spotMeta` (`universe[].index`, not the array position). Stables at $1. A token with no price anywhere is unknown, not a silent $0. |
| AsterDEX | Invisible to both DeBank and Zerion (off-chain engine). | No keyless read. `accountPrivacy: enabled` blocks the public RPC. A V3 read (`GET fapi.asterdex.com/fapi/v3/balance` and `positionRisk`) needs an API-wallet EIP-712 signature; that key can trade, so it is not wired here. Without it the rows are a manual snapshot, dated, and stale after 7 days. |

`scripts/positions.py` remains the daily machine-readable lister
(registry, Morpho, Merkl, HL, TonAPI, Solana). `scripts/zerion_positions.py`
is the Zerion cross-check (`ZERION_API_KEY` in the environment, Basic
auth, key as the username). Reconcile per-wallet totals: within 3% is
price drift. A protocol on DeBank and missing from both scripts is a
gap, not a rounding error. The cross-check rules are offline-tested:

```bash
python3 -m unittest scripts/test_snapshot_crosscheck.py
```

Perp rows on the Google Sheet use **margin** as the position value,
with unrealized P&L in the label, not added to the value. Aster
cross-margin position rows are $0 because the margin is already on
the Futures Account row. `positions.py` still reports Hyperliquid
current value as margin + unrealized P&L — say which basis a total
uses.

### Data-integrity rules

1. **Zerion is eventually consistent.** The same request seconds apart
   returns different sets (rewards flicker). Fetch twice and union by
   position id.
2. **Receipt tokens are not a second copy of the deposit.** With
   `filter[positions]=no_filter`, Zerion can return both the Maple
   position and the syrupUSDC wallet token (observed +$9.2k phantom).
   Known receipts (`syrupUSDC`, `syrupUSDT`, `jUSDC`, `fUSDT`, `fUSDC`,
   `sUSDe`, `stETH`, `wstETH`, `xGRAIL`) are dropped when that protocol
   position is present, and relabeled to the protocol when it is not.
3. **swap.coffee prices on thin receipts go stale** (USDT-SLP quoted
   +8% versus TonAPI). Over 5% divergence, TonAPI wins. Never silently
   trust one graph for an LP receipt. Sentry redemption rates (Storm,
   fragSOL, ERC-4626) still outrank both.
4. **Hyperliquid spot marks.** `spotMetaAndAssetCtxs` returns `ctxs`
   indexed by each pair's `index` field, not by its place in
   `universe`. Zipping `ctxs[i]` to `universe[i]` prices a token off
   the wrong market (a draft priced UPUMP at $46,800 and MAX at $3.9M).
   `positions.py` uses `l2Book` on `universe[].index` and does not zip
   those arrays. Do not add a zip. A missing price is unknown. Do not
   revive the old "no perp oracle ⇒ $0" rule — it zeroed a real UPUMP
   balance (~$644 on 2026-07-10).
5. **Snapshot dust.** The snapshot CSV drops rows under $0.50, except
   wallets marked keep-all-dust, where a real sub-$0.50 balance is
   kept because it documents state (that is how a Solend obligation
   was first seen). This filter does not apply to scam jettons.
6. **TON spam.** Drop a jetton that is both unverified
   (`verification != "WHITELISTED"`) and has no price TonAPI or
   swap.coffee will confirm. That includes `keep_all_dust` wallets.
   "GRAM" alone is not spam — Coffee's "GRAM/USDT LP" is a real
   position. The lister's existing keyword filter (UNLOCK, FROZEN,
   GRAMEVENT, and the homoglyph poison token) still applies.

### Updating the DeFi tab

The sheet is an output. Invested amounts, PnL, and "current" prices
never come from a previous snapshot. Aggregates are recomputed from
the rows just fetched.

Build the tab from the merged view: DeBank-discovered EVM positions,
valued by the per-venue rule above, plus the TON and Solana API rows.
Spreadsheet `1aunLbpNGo85WqrMHiIsy6nFUija4Lnjot-rIhE-pGU8`, tab `DeFi`.
Write with `gws` (Sheets scope). Preserve the layout: title row 1
`DeFi Snapshot — <date> (sources)`, header row 2, positions grouped by
wallet, one `<label> TOTAL (<address>)` row whose value is a `=SUM()`
of that block, then a GRAND TOTAL row. Re-read the tab immediately
before writing — row numbers shift. Clear leftover rows when the new
table is shorter. Mirror the grand total into the stable cell
`DeFi!I1` (value in I1, label `GRAND TOTAL:` in H1). `Totals!C7` and
`Totals!C11` reference `DeFi!I1`. A snapshot that only moves the
grand-total row breaks Totals.

The sheet's live price formulas live in `dzianisv/GoogleAppScripts`
(`GoogleScript/Crypto.gs`, `quoteCoinmarketcap()`), not in this repo.
Do not keep a second copy. The function hits CoinMarketCap's keyless
website quote endpoint in one batched request, with retry and a
last-known-good price. ASTER is CMC id 36341, not CoinGecko's `astar`.
TON/Toncoin is CMC id 11419 (the symbol there is now "GRAM"); that id
is the accepted mapping. TRUMP has no reliable CMC or GOOGLEFINANCE
quote — a sheet price for it is a confirmed manual figure, not a live
formula.

### Snapshot gaps (do not hide them)

- **Lighter.** DeBank shows it; Zerion does not. A public read exists
  (`GET https://mainnet.zklighter.elliot.ai/api/v1/account?by=l1_address&value=<addr>`)
  but the cross-margin fields (`available_balance`, `collateral`,
  per-position initial margin) are not pinned to "cash the investor
  can withdraw". Do not auto-sum them. Carry a dated manual figure
  until that relationship is verified. A July 2026 DeBank print
  (~$595 on one wallet) is stale, not a current balance.
- **AsterDEX.** Privacy mode blocks a keyless read. The credentialed
  V3 module is not wired: the API-wallet key can trade. A 2026-07-10
  manual snapshot (ASTER $3,322.32, USDC $964.17, LINEA $83.16, token
  quantities unknown for ASTER and LINEA) is stale. Re-read by hand
  each snapshot. Do not confuse it with a Hyperliquid ASTER perp.
- **swap.coffee staking** needs a TON-proof (a wallet signature).
  Staked TON is visible here only as a receipt jetton.
- **FIVA yield tokens.** A matured YT jetton priced at $0 can still
  have unclaimed pre-maturity yield on the FIVA dashboard
  (`app.thefiva.com`). No public REST path found
  (`api2.thefiva.com` user/rewards/claimable routes 404). That claim
  is a manual check, not a $0 proof.
- **Solend** in this skill is the tx-history share reconciliation in
  `positions.py` (the obligation `depositedAmount` field is stale).
  Do not replace it with a `marketValue` read from the obligation
  account.

## History audit (realized yield)

When asked to audit, review, or "run over" vault/LP history, or to
compute realized yield, use this mode. Print one row per position
(open and closed) with exactly these columns, in this order:

| Wallet (label + address) | Chain | DeFi app | Vault name + link | Asset type | Deposited (date) | Withdrawn (date or "open") | Amount deposited (USD) | PnL (USD, %, APY) |
|---|---|---|---|---|---|---|---|---|

- PnL = withdrawn + rewards + compensation + current value − deposited.
  APY is annualized over the holding period (dollar-day weighted when
  several rows are blended). A same-day round trip uses one day.
- Below the table: totals (deposited, PnL, yield PnL, blended APY)
  and data gaps. Unknown fields say "unknown" and why.
- Also save the same rows as a CSV (`scripts/history_audit.py --out`).
- Never invent a number. An unpriced reward stays on the row as
  unknown. It is not forced to $0 and the row is not dropped.

```bash
python3 scripts/history_audit.py --ledger ledger.json --now <unix> --out audit.csv
python3 scripts/history_audit.py --fetch --evm <addr> --ton <addr> --sol <addr> \
    --label <addr>:<name> --now <unix> --out audit.csv
```

Addresses and labels come from the command line only. `--now` is the
caller-supplied "as of" timestamp for open-position APY. There is no
pinned clock and no wallet-specific expected balance in the tests.

### Method (wallet boundary)

Two stages. Stage 1 is a flat transfer ledger. Stage 2 attributes
positions from that ledger.

Cluster mode is the default for a connected book: every `--label`
address is one entity. A transfer from one owned wallet to another
nets to zero and is not a gain or a loss. Single-wallet mode
(`--no-cluster`) is only for a wallet that does not move funds to
the others.

A rotation (stable → vault A → stable → vault B) never leaves the
book, so it is not capital in or capital out. Vault A's withdrawal
cancels its deposit inside the position row; only the yield remains.

Conservation, checked on every run that is fully priced:

```
anchor = idle stables + open yield-position value + capital_out − capital_in
```

Capital in/out is stables that cross the book boundary: an external
EOA, or a bridge in the registry. A protocol contract is not capital.
If `|anchor − stable PnL| > $0.01`, the difference is an explicit
**Unattributed** row, not a silent bucket. Directional positions
(stETH, fragSOL, TON-SLP) are reported and excluded from that
stable anchor. Priced non-stable reward tokens (STG, AERO, …) sit
on the position row and are named in the gaps as outside the stable
anchor. If any stable or open position is unpriced, the anchor is
not closed and the report says so — it does not invent the residual.

If a live idle-stable read is passed (`--idle-rpc`) and it disagrees
with the ledger by more than `max($500, 3%)`, the script exits
non-zero and prints `refusing to emit a PnL number`.

### Chains

| Chain | History |
|---|---|
| Ethereum, Base, Arbitrum, Optimism, Polygon, Avalanche | Blockscout v2, then v1, then Rabby. The fuller successful source wins. |
| TON | TonAPI account events, cursor `next_from` / `before_lt`. `USD₮` is normalized to USDT. |
| Solana | `getSignaturesForAddress` with a `before` cursor, then `getTransaction`. A null `getTransaction` is a failed fetch, not a skipped signature. |
| Hyperliquid | `userNonFundingLedgerUpdates` vault deposit/withdraw plus `userVaultEquities`. The ledger method has no cursor; missing deposits are a gap. |
| re.al | **No fetcher.** Halted July 2025. A LayerZero send toward chain 237 is recorded on the source chain and flagged unverified. Do not invent a redeemed balance. |

### History fetching

A full page is never the whole history.

- Blockscout v2 follows `next_page_params`. HTTP 403 is a failure,
  not an empty wallet.
- Blockscout v1 walks `page` / `offset` (page size 100). If a later
  page repeats an earlier page, the source is **truncated** and its
  rows are discarded. The old one-shot 10k page is not used.
- Rabby `GET https://api.rabby.io/v1/user/all_history_list` is paged
  with `start_time` (exclusive upper bound) until a short page. A
  page that does not advance is truncated.
- The successful source with the most distinct transactions is kept.
  A tie goes to the source that priced more rows. A shorter Blockscout
  extract does not hide transfers Rabby has. If every source fails,
  the chain is incomplete, not "no activity".
- `api.debank.com` is not called. Rabby history is transfers only.
  A per-transfer `price` may price a reward token at claim time.
  A Rabby/DeBank price is never a receipt-token NAV (sUSDe, syrupUSDC,
  vault shares). Stables in the address map are face value $1.
- Requests send `User-Agent: crypto-portfolio-sentry/1.0`. A 403 from
  a public RPC or explorer is a filter/UA problem until proven
  otherwise.

### Labeling, rewards, compensation

DeFi app comes from `scripts/protocol_registry.json`: chain + contract
address → protocol, vault name, asset type. The token symbol is not
consulted. A symbol that starts with `moo` is not Beefy, and a symbol
that starts with `yv` is not Yearn, unless that contract is in the
registry as that protocol. An address with no entry is **Unidentified**
and still listed, with a gap. The Silo share
`0x583912292928aa54244f2bb5422daf268e7be77f` (silo
`0xeb42de7d17dfaffd03af48c2a51c3fb7274d3396`) is Silo. Morpho oevUSDC
`0x68aea7b82df6ccdf76235d46445ed83f85f845a3` is Morpho. Beefy CLM
receipts (`rcow…`) are Beefy (CLM) by address.

Inflows from the Merkl distributor
`0x3Ef3D8bA38EBe18DB133cEc108f4D14CE00Dd9Ae` are rewards. They are
priced (stable face value, or the transfer's claim-time price) and
kept. They are not zeroed and not dropped. A Merkl breakdown whose
`reason` is `resolv-compensation` is compensation on the exmUSDC
vault `0x23479229e52Ab6aaD312D0B03DF9F33B46753B5e`, same link as
`positions.py`. The row shows deposited, recovered, compensation,
current, and net as separate figures in the notes. Compensation is
not a second profit line and not blended into ordinary pool yield.
A stuck vault (balance > 0, withdrawable 0) stays "open"; its paper
share value is not the current value. Pass that with `--valuations`.
Without a valuation, current value is unknown.

A reward token that is later sent out (usually a swap to stables)
is flagged: claim-time value and swap proceeds must not both be
counted. Spam is a URL, a domain, or a homoglyph. The words reward,
claim, and redeem are not spam.

### Tests

Offline, fixture-based, no network, no wallet-specific expected balance:

```bash
python3 -m unittest scripts/test_history_audit.py
```

The reconciliation fixture rebuilds the positions a Blockscout-only,
four-chain, symbol-substring pass missed or mislabeled: AlienBase on
Base (~+$1,422), Beefy vaults including CLM, Stargate on Avalanche
with STG rewards, Pearl USDC/USDR on Polygon, the USDR send toward
re.al (flagged, not invented), Silo not labeled Beefy, Morpho oevUSDC
not labeled Yearn, the $5,110.46 Merkl compensation on exmUSDC, and
TON (Storm, EVAA) and Solana (Solend, Jupiter, fragSOL) positions.
Wallets in the fixture are synthetic.

### Still not recoverable from this script

- re.al balances after the halt. Source-chain LayerZero sends only.
- AsterDEX and Lighter. Account privacy; no keyless read.
- Concentrated-liquidity NFT math (tick / `sqrtPriceX96`). USD is
  taken from the stable legs in the history. If the indexer omits
  those legs, the position is a gap, not a guessed value.
- A reward token sold for stables needs the resale gap reviewed; the
  script does not yet drop one of the two legs automatically.
- Solend cToken mints and reward-gauge addresses that are not in
  `protocol_registry.json` stay Unidentified until the address is
  added. They are still listed. Do not guess them from the symbol.
- The daily lister (`positions.py`) is a separate path. It still
  does not paginate Base history. Realized-yield questions use
  `history_audit.py`.

## Watchlist (protocols, not positions)

| Asset | Story that must hold | What breaks it |
|---|---|---|
| Maple syrupUSDC | Overcollateralized institutional loans, collateral covers book | Borrower default, collateral shortfall, self-lending, withdrawal queue freeze |
| Fluid fUSDT | Overcollateralized lending, clean oracles | Bad debt, oracle failure, exploit, DEX/lending pause |
| Morpho exmUSDC vault (Base) | Vault share price only rises; underlying markets liquidate cleanly | Share price drop (bad debt), market failure |
| Ethena sUSDe | sUSDe tracks $1 + yield | Depeg, reserve shortfall |
| Lido stETH | stETH tracks ETH 1:1 | stETH/ETH ratio < 0.98 |
| Reserve eUSD (Electronic Dollar) | eUSD tracks $1 | Depeg |
| Hyperliquid HLP vault | Vault equity only rises when market-making and liquidations are profitable | Equity down >2% in a day (vault took losses) |
| Solend (Save) cUSDC | cToken exchange rate only rises; reserves liquid | Rate drop, bad debt, withdrawal freeze |
| Storm SLP (USDT/TON) | Vault rate only rises net of trader P&L | Rate drop, vault pause |
| DeDust / Coffee LP (TON) | Pool fees accrue, LP redeemable | Pool drain, depeg of a pool leg |
| Fragmetric fragSOL | Redemption rate (SOL/fragSOL) only rises | Rate drop, exit-queue freeze |
| Veranta jUSDC (junior tranche) | Junior tranche absorbs losses first, yield compensates | Tranche writedown, withdrawal freeze — contract unresolved, DeBank only |
| AsterDEX / Lighter perps | Margin + liquidation price as shown in-app | Liquidation — in-app only, no keyless read |
| cbBTC (Arbitrum/Base) | Wrapped BTC tracks BTC 1:1, Coinbase custody | cbBTC/BTC depeg, custody freeze |
| USDC / USDT | Pegged to $1 | Outside $0.98–$1.02 |

Position status (Dec 6, 2026 — dated, re-verify live before quoting):
Fluid fUSDT EXITED Dec 6 (USDT back in B3); Maple B3 EXITED Dec 5
(USDC settled in B3); Maple L3 syrupUSDC is STILL HELD on Ethereum,
NOT in any withdrawal queue — a Dec 6 request was sent from the
wrong (Base) wallet and queued nothing. Never report L3 Maple
queued/settled until USDC lands on L3 Ethereum and the amount is
verified live. Beefy / Seamless / Velodrome have no daily
balance row and no news feed (only SEAM dust is named) — a live
balance there is a manual check, not a watch.py row. History
audits label the vaults that are in `scripts/protocol_registry.json`
by contract address.

Collateral behind the loans (BTC, ETH, XRP for Maple) matters only
through the story: a price crash is not a break by itself —
overcollateralized loans are built to survive it. A collateral
*depeg* or a liquidation failure is.

## Layer 1 — the script

```bash
python3 scripts/watch.py [--state PATH] [--test-notify] [--hlp WALLET:VAULT]
```

`--hlp WALLET:VAULT` is repeatable — one per wallet/vault pair.
Wallet and vault addresses come from the command line only and are
never hardcoded in the skill.

### API calls

CoinGecko, keyless:

```
GET https://api.coingecko.com/api/v3/simple/price?ids=syrupusdc,ethena-staked-usde,lido-staked-ether,ethereum,usd-coin,tether&vs_currencies=usd
```

eUSD has a CoinGecko listing — Reserve Protocol Electronic Dollar
is `electronic-usd` (the "eusd" id is an unrelated microcap — never
use it; it once printed $0.00001 and faked a depeg). eUSD's contract
on Base is `0xCfA3Ef56d303AE4fAabA0592388F19d7C3399FB4`, 18 decimals,
and the unified lister reads its balance via eth_call on Base (see
"Unified listing") and prices it via CoinGecko `electronic-usd`
(the Dec 4 Merkl $0.9984 print is a dated reference only —
never a price fallback; no live price = UNPRICED, Dec 6 rule).

Morpho vault share price, keyless GraphQL (retires 2027-01-31;
replacement: `GET https://api.morpho.org/v0/vaults-v1/{chain_id}:{address}/state`):

```
POST https://api.morpho.org/graphql
{"query": "query { vaultByAddress(address: \"0x23479229e52Ab6aaD312D0B03DF9F33B46753B5e\", chainId: 8453) { state { totalAssets totalSupply } } }"}
share price = totalAssets/1e6 / (totalSupply/1e18)
```

Hyperliquid HLP vault equity + APR, keyless:

```
POST https://api.hyperliquid.xyz/info
{"type": "userVaultEquities", "user": "<wallet>"}
-> find the vault address -> equity in USDC
POST https://api.hyperliquid.xyz/info
{"type": "vaultDetails", "vaultAddress": "<vault>"}
-> name + apr (fraction, e.g. 0.1228 = 12.28%)
```

### Thresholds

- USDC / USDT / eUSD outside **$0.98–$1.02** → ALERT (depeg).
- syrupUSDC / sUSDe down **>2% vs yesterday** → ALERT (NAV impairment).
- stETH/ETH ratio **< 0.98** → ALERT (stETH depeg; never judge stETH
  by its USD price — ETH moves).
- Morpho vault share price down **>1% vs yesterday** → ALERT
  (vault took bad debt / a haircut).
- Hyperliquid HLP vault equity down **>2% vs yesterday** → ALERT
  (vault took losses; HLP is the counterparty to liquidations and
  market-making). HLP **APR is PRINTED, never alerted** — it moves
  with market conditions, it is not a break. Example, verified
  2026-12-04: HLP vault APR 12.28% (equity is the owner's — never
  print it in the skill).
- Morpho market utilization **>90%** is PRINTED, never alerted
  (threshold reused from DefiAlerts; two markets sit above 0.90
  today — high utilization is normal in a busy lending market, it
  means withdrawals may queue, not that money is lost).
- Never alert on a position's own size: withdrawals are the owner's
  action. Only the share price is protocol-side.

### State and alerting

State: `~/.cache/crypto-portfolio-sentry/state.json` — yesterday's prices (the
baseline), the vault share price, HLP vault equities (the baseline,
keyed by vault address), per-check `alerted` flags (one alert
per episode; the flag clears when the check passes again), `chat_id`
and `notify_cmd`.

The script is the only alerter for layer 1. On ALERT it sends a
Telegram message itself via `notify_cmd + [chat_id, text]`. With no
`chat_id` it prints TELEGRAM PENDING and nothing is sent; the cron
delivers the alert in chat instead. Exit 0 on a good price read (even
with alerts), 1 if the price fetch fails — a failed fetch never
touches state. A failed Morpho fetch is non-fatal (MORPHO ERROR,
prices still stand).

### scripts/discover.py (optional helper, not part of the daily alert)

```bash
python3 scripts/discover.py <wallet> [<wallet> ...] [--chain ethereum|base|all]
```

Lists live Morpho vault positions for the given wallets (keyless
GraphQL). Addresses come from the command line only and are never
stored. Use it when a new wallet appears and the owner wants to
know whether it holds a watched vault.

### Maple credit check (scripts/maple_check.py)

```bash
python3 scripts/maple_check.py [--state PATH] [--backtest]
```

Daily loan-book health for the syrup pools — the look inside Maple
that watch.py cannot do (it only sees prices and NAVs). One keyless
GraphQL call, stdlib only, print-only WARN lines (no Telegram — the
cron reads the output and decides delivery).

Exact query:

```
POST https://api.maple.finance/v2/graphql
{ syrupGlobals { collateralRatio collateralValue loansValue apy
                 aumTimeSeries(range: WEEK) { loansUsd collateralUsd } } }
```

Field scales (verified live Dec 5, 2026): collateralRatio is percent
x 1e6 (136121813 -> 136.12%); collateralValue / loansValue are USD x
1e6; apy is a fraction x 1e30, so percent = raw / 1e28 (5.11%).
Schema quirks found by probing (introspection is disabled): `spotApy`
does not exist — the APY field is `apy`; `aumTimeSeries` is nested
under `syrupGlobals` and REQUIRES `range: TimeRange!` (WEEK = last 7
daily points); `AumTimePoint` has no `date` field (points are ordered
oldest to newest); `assetsUsd` in the series jumps erratically and is
not used. The series ratio (collateral/loans per point) sits on a
different perimeter from `syrupGlobals.collateralRatio` (117-126% vs
136% on Dec 5) — use the series for 7-day DELTAS only, never mix the
levels.

Thresholds (all WARN, never auto-alert):
- (a) collateralRatio < 150%. Observed: 148.35% (May 18, Yearn),
  152.47% (Nov 13), 151.6% (Nov 16), ~153.9% (Nov 26, LlamaRisk/TID).
  150% sits just below the November range. (Yearn's own monitor uses
  a looser 140% line.) Live Dec 5: 136.12% — already below the line.
- (b) series ratio down >3pp in 7 days. Nov 13-26 it moved +1.4pp
  over 13 days; a 3pp weekly drop is outside that. Live week Dec 5:
  -7.6pp — fires.
- (c) series loansUsd down >10% in 7 days (deposit flight).
  Reference case: pool assets $856M -> $615M (-28%) Nov 19-26, 2026.
  Live week Dec 5: -10.7% — fires.
- (d) syrupUSDC NAV up <0.05% in 7 days (CoinGecko market_chart)
  while apy >4% (yield not accruing). At ~5% APY the healthy weekly
  rise is ~0.096% (5.11/52) — the live week printed +0.095%, so a
  literal 0.1% line would false-fire on a healthy week; the line is
  half the expected accrual.

State: `~/.cache/crypto-portfolio-sentry/maple_state.json` (daily
snapshot log, 30 days). Exit 0 on a good read even with warnings, 1
on a Maple fetch failure (state untouched). A failed CoinGecko fetch
only skips check (d). `--backtest` runs the checks on the published
Nov 2026 reference points (must be ALL PASS).

Cannot see (stays a periodic agent deep-dive, triggered by these
warnings or monthly): borrower identities, the affiliated-wallet share
of loans (Nov 2026 Bitquery: 70% to Maple-affiliated wallets at 2.7%
vs 7% market), loan rates, borrower concentration (top-3 = 66% of the
book, Nov 26), per-loan margin-call distance (two XRP loans at
~136-139% coverage, 2-4% from margin call). No public endpoint
exposes them — they need on-chain tracing and third-party assessments
(Bitquery, LlamaRisk, TID). Note: (b)/(c) can fire in a broad crypto
selloff (collateral prices falling) — a firing means "look at the
book", not "money is lost"; check whether the driver is prices or
loan-book shrinkage.

## Unified listing (scripts/positions.py)

The common listing logic: one script, every wallet, every chain —
positions, pools, what is inside each, how much yield it gives, and
what risks each carries. The default (unprompted) run prints ALL
positions for ALL wallets in ONE table:

```
Wallet | Asset | Protocol/app | APY | Total invested | Current Value
       | Date deposited | Possible risks
```

```bash
python3 scripts/positions.py --evm <addr> [--evm ...] \
                             --ton <addr> [--ton ...] \
                             --sol <addr> [--sol ...] \
                             [--label <addr>:<name> ...] \
                             [--deposit-cache PATH] [--refresh-deposits]
```

Addresses come from the command line only and are never hardcoded.
No balances or USD values are ever written into this skill.
`--label` gives each wallet a short display name (L1, L3, B1, B3,
B5, T1, SOL.L1, SOL.2, plus the sixth EVM wallet found Dec 6, 2026
holding cbBTC on Arbitrum) — the cron body carries the addresses
and labels; neither is hardcoded in this skill. A wallet missing
from the cron's `--evm` list is invisible to the lister no matter
what the registry covers — when a new wallet appears, the cron
body, not just this skill, must be updated.

### Total invested — one uniform rule

Total invested = the sum of the underlying tokens the wallet
actually sent INTO the protocol, read from transaction history.
No per-protocol forensics, no historical exchange rates at deposit
blocks, no Sheet snapshot — the July 2026 Sheet is NEVER a source
for invested amounts (the owner rejected that approach Dec 4).
n/d is a LAST resort, only when the deposit txs genuinely cannot
be found keyless, with a one-line reason — never the default
posture. Approximations are labelled plainly ("≈", "net flow").

- **EVM vault/receipt tokens:** one Blockscout `tokentx` scan per
  wallet (eth.blockscout.com, `sort=asc` — the
  `contractaddress+sort=asc` combination 500s, so the filter is
  client-side; a `User-Agent` header is required, the urllib
  default gets 403). Net underlying sent to the vault/mint
  contract minus received back (redemptions). The receipt-token
  mint in the same tx confirms which position it belongs to.
- **Solana:** `getSignaturesForAddress` + `getTransaction` on the
  Solend obligation (or the receipt-token account) — per-mint
  balance deltas for wallet-owned accounts, net sent in.
- **TON:** TonAPI jetton transfer history — the TON/USDT sent into
  the pool (USDT-SLP: net USDT flow to/from the Storm USDT vault,
  deduped by event_id).
- **Wallet stables (USDC/USDT/eUSD sitting in the wallet):**
  invested = current balance — it is cash, no deposit to
  reconstruct, do not overthink it.
- **Hyperliquid HLP:** the vault deposits from the HL ledger
  (`userNonFundingLedgerUpdates`, `vaultDeposit` − `vaultWithdraw`
  for the vault) — the USDC the wallet sent into the vault. (The
  Arbitrum bridge funding is NOT the HLP invested — it also funds
  spot and perps.)
- **Hyperliquid spot:** net USD spent on buys minus sells, from
  `userFills` (spot pairs only, `@N` coins; perp fills excluded —
  a perp has no deposit principal). `userFills` returns the full
  history for these wallets; if the API truncates, invested is
  understated.
- **Perps:** invested = current `marginUsed`, labelled "(current
  margin)" — margin committed, not historical principal.
- **Merkl rewards:** $0.00 invested — rewards, nothing was
  deposited. That is the denominator, never the income: claimed and
  claimable rewards are yield of the pool that earned them and must
  appear in that pool's row/APY (see "Incentives and headline APY").
- **USD at deposit-date price** only where it is cheap to get
  (DefiLlama historical prices, keyless, at the first-deposit
  date — used for stETH/ETH and fragSOL/SOL); otherwise token
  units alone with the deposit date — that is enough, do not chase
  perfect USD precision.
- **Date deposited** = date of the first deposit tx found the same
  way. "≤ 2026-07-23" only if the tx history cannot be fetched AND
  the position is known to predate the July snapshot — say so
  explicitly (used for TON-SLP, DeDust LP, Coffee LP, YT USDT-SLP).
- **Deposit cache:** `~/.cache/crypto-portfolio-sentry/deposits.json`,
  7-day TTL; `--refresh-deposits` forces a live re-read. Deposits
  change rarely; the daily run reuses the cache.

### Method table — per position type, how invested was obtained

| Position | Method | Result (Dec 4, 2026) |
|---|---|---|
| Maple syrupUSDC (L3 still held, not queued; B3 exited Dec 5, 2026) | tx-sum: net USDC to SyrupRouter `0x134ccaaa4f1e4552ec8aecb9e4a2360ddcf8df76` | L3 $9,005.84 (1 dep, 2026-01-03); B3 $8,223.10 (2 dep, 2025-11-01 + 2026-01-03) |
| Fluid fUSDT (B3, exited Dec 6, 2026 — method kept for re-entry) | tx-sum: net USDT to FluidLiquidityProxy `0x52aa899454998be5b000ad077a46bbe360f4e497` | $14,633.00 net (15,633 dep 2026-06-25 − 1,000 redeemed 2026-08-19) |
| sUSDe (L3) | tx-sum: net USDe to StakedUSDe `0x9d39A5DE30e57443BfF2A8307A4256c8797A3497` | $2,886.63 USDe staked 2026-01-04 (2,376.84 sUSDe minted) |
| stETH (L3) | tx-sum: net mints from 0x0 + DefiLlama historical ETH price at first mint (noon UTC) | 1.3871 ETH ≈ $6,150.14 (minted 2025-09-11, ETH $4,433.65) |
| Morpho exmUSDC (L3, Base) | history audit, not this lister — Base Blockscout is often 403; `history_audit.py` falls back to Rabby history | Daily lister still has no paginated Base tokentx. Realized yield uses History audit. |
| Hyperliquid HLP (L3) | protocol API: HL ledger `vaultDeposit` − `vaultWithdraw` | $5,000.00 (2,000 + 3,000 on 2025-10-25) |
| Hyperliquid spot (HYPE/USOL/UPUMP) | protocol API: net buy fills | L3 HYPE $4,602.78, USOL $2,499.82; L1 HYPE $2,249.98, UPUMP $1,750.00 |
| Hyperliquid perps (JUP/ASTER) | current margin | labelled "(current margin)" |
| Solend cUSDC (SOL.L1) | tx-sum: net USDC flow on the obligation | $16,020.37 net (26,020.37 dep 2025-09-10 − 10,000 wd) — live = tx-history shares × live Solend API rate (≈ $16,666 at the retired July 1.302; ≈ $16,888 at the Dec 6, 2026 live rate 1.319353) |
| Solend cUSDS (SOL.L1, 2nd obligation) | tx-sum: net USDS flow | −$58.24 net (2,165.38 dep 2025-02-14 − 2,223.62 out 2025-09-10) — live $0 (stale entry, fully withdrawn, see below) |
| Solend cSOL (SOL.L1) | tx-sum: net SOL flow | ~0.0013 SOL net (3.00 dep, 3.00 wd) — live $0 (stale entry, fully withdrawn, see below) |
| Solend cUSDC (SOL.2) | tx-sum: net USDC flow on SOL.2's obligation | computed live per run — live $0 (stale entry, fully withdrawn, see below) |
| fragSOL (SOL.L1) | tx-sum: net SOL flow on the fragSOL token account (tx fee + created-account rent added back — not principal); USD per deposit date (DefiLlama historical); live = balance × fund-account redemption rate × SOL price | 43.2156 SOL ≈ $6,106.28 over 3 deposits (Sep–Nov 2025); rate 1.1493981 SOL (Dec 6, 2026) |
| jlUSDS (SOL.L1) | tx-sum: net USDS flow on the jlUSDS token account — minted with Sky USDS, NOT USDC (verified Dec 4: the ATA's single tx shows USDS −1,237.02) | $1,237.02 USDS (1 tx) |
| Storm USDT-SLP (T1) | tx-sum: net USDT flow to/from the Storm USDT vault (TonAPI) | $9,671.87 net (11,630.48 dep − 1,958.61 wd, first 2025-02-03) |
| Storm TON-SLP (T1) | n/d — TonAPI history returns only 3 transfers netting to 0; mints not visible | check in the Storm app |
| DeDust LP / Coffee LP (T1) | n/d — LP deposit amounts need pool tx parsing | check in the DeDust / Coffee app |
| cbBTC (Arbitrum, sixth EVM wallet) | n/d in lister — cost basis is 1inch trade history (Blockscout tokentx per chain), not a deposit | balance priced live via registry (added Dec 7, 2026) |
| Wallet USDC/USDT/eUSD | wallet balance (cash) | current balance |
| Wallet tokens (MORPHO, PAXG, OP, LINEA, STRK, POL, JUP, ETH, SOL, TON, cbETH, MAX) | n/d — no deposit tx; cost basis needs trade history | cbETH/MAX arrived as transfers from his own wallets (no purchase price) |
| Merkl rewards | $0.00 (rewards — nothing deposited) | — |

**Bugs found by the first live run (Dec 4) — do not reintroduce:**

- **Solend entry offsets:** an obligation's deposit entries are
  read at reserve 204+88i, shares = u64 LE at 236+88i. Reading
  the reserve at 202 (2 bytes early) returns garbage pubkeys and
  astronomic shares — the first run lost every Solend row this
  way. Verified against the known shares: 12,800,195,893 /
  19,883,960,604 / 2,577,108,348 / 2,108,980,051.
- **USDe contract:** Ethena USDe is
  `0x4c9EDD5852cd905f086C759E8383e09bff1E68b3` (40 hex chars). A
  truncated 38-char constant silently matched nothing and printed
  sUSDe invested as $0.00. Verify contract constants against a
  live tokentx dump before trusting a zero.
- **HL spot pricing:** `l2Book` takes `"@<pair index>"` from
  `spotMeta` — `"HYPE-SPOT"` 500s. `tokenDetails` is not needed —
  the spot balance already carries the symbol.
- **Morpho GraphQL:** `marketPositions { market { uniqueKey } }`
  400s — `uniqueKey` does not exist on Market. Use
  `marketPositions { healthFactor }` (vaultPositions alone also
  works).
- **Merkl:** the endpoint is
  `GET /v4/users/<addr>/rewards?chainId=<id>` (returns a LIST of
  chain objects); `/v4/rewards?user=` 400s.
- **Merkl amounts are raw units:** divide by the token's
  `decimals` before multiplying by the price. Multiplying the raw
  amount printed $292 trillion of eUSD on the first run.
- **Merkl claimable is amount − claimed (Dec 5 fix):** `amount`
  is the CUMULATIVE allocation, not what's left — the Dec 4 read
  printed ~$5,596 claimable when L3 had already claimed ~$5,549
  in full and only L1's eUSD 48.19 (~$48) was still claimable.
  Compare in raw integer units (a fully claimed reward is exactly
  zero). `pending` is earned-but-not-yet-in-a-Merkle-root, NOT
  claimable — ignore it. Claimed totals go in a NOTES line, not
  rows, so they stay visible without double-counting the total
  (claimed tokens already sit in the wallet balances).
- **Merkl compensation links to its position row (Dec 5):** a payout
  whose breakdown `reason` is a known compensation campaign
  (`resolv-compensation` → L3's exmUSDC vault `0x2347…`) is shown
  on that row's risk column (`Merkl Resolv compensation $5,110.46
  claimed — see Resolv loss (open)`), so the loss and its
  compensation stay visible together in the table. Only reasons
  with an identifiable position are linked; the rest stays in the
  generic claimed NOTES line.
- **Solend reserve mint:** bytes 42..74 of the reserve account's
  raw data (base64). `getAccountInfo` with `encoding=jsonParsed`
  does not parse Solend-owned accounts — it returns a base64
  list, and indexing `["parsed"]` on it fails.
- **HL spot balances:** `spotClearinghouseState`, not
  `clearinghouseState`. Reading `spotState` from the perps
  response returns nothing and loses every spot row.
- **Storm rate/APR:** top-level fields of the vault object
  (`v["rate"]` in nano units, `v["apr"]["year"]`), NOT in
  `config`. Reading them from `config` returned None and left
  every SLP unpriced.
- **TON spam filter:** "GRAM" alone is not a spam signal — the
  Coffee DEX LP token is "GRAM/USDT LP" and is a real position.
  Filter on UNLOCK / FROZEN / GRAMEVENT / USD₮ / SWPG / $BLUM /
  TSLA / UNFREEZE instead.
- **Unpriced rows are never dropped:** a token with no price
  stays in the table with usd=None. Price fallback chain:
  on-chain NAV/rate (4626 receipts) → CoinGecko → DeFiLlama by
  contract → UNPRICED. No static fallback (Dec 6, 2026 audit:
  the undated eUSD $0.9984 static price was a stale figure
  shipped silently). (CoinGecko dropped `lido-staked-ether` on
  Dec 4 and the first run lost the stETH row.)
- **cSOL shares are lamports (÷1e9), not ÷1e6:** the cSOL
  shares 2,577,108,348 = 2.577 SOL. Dividing by 1e6 priced the
  position at $2,577 instead of ~$170 (run 3). cUSDC/cUSDS
  shares are ÷1e6 (their reserves are 6-decimal); cSOL's reserve
  is 9-decimal. Price cSOL at shares × live Solend API
  `cTokenExchangeRate` × SOL price (Dec 6, 2026: the old code
  dropped the rate and floored at 1.0 — fragSOL class).
- **TON USDT symbol is "USD₮" (U+20AE):** the real USDT jetton
  on TON is symbolled `USD₮`, and the jettons request must pass
  `currencies=usd` — without it TonAPI returns no price, the
  symbol matches the homoglyph spam filter, and the wallet's
  288.23 USDT row silently disappears (run 3). Normalize
  `USD₮` → `USDT` on read; also skip on TonAPI's
  `verification == "blacklist"` and treat price 0 as no price.
- **Signed Solana flows:** deposit txs are stored SIGNED
  (deposits positive, withdrawals negative) so the USD nets
  correctly. Storing deposits only priced cSOL's invested at
  $662.50 (the gross deposits) for a net 0.0136 SOL position
  (run 3). For a ~zero net, show the net in SOL at the current
  price and the dep/wd counts, not the gross deposit USD.
- **APRs need DefiLlama yields:** the rewrite dropped the
  yields lookup and every row printed n/d (run 3). `finalize`
  now maps the largest-TVL pool per project+symbol (maple/USDC,
  ethena-usde/SUSDE, fluid-lending/USDT, lido/STETH, save/USDC)
  onto rows whose APR is still None. The Ethena pool's project
  is `ethena-usde`, not `ethena` — matching on `ethena` alone
  left sUSDe at n/d. HLP keeps vaultDetails, Storm SLP keeps
  the Storm API.
- **jlUSDS price is DeFiLlama-only:** CoinGecko has no listing
  (returns `{}`); the rewrite passed None and left the row
  unpriced (runs 3–4). Price it with `price_llama("solana",
  JLUSDS_MINT)` — $1.074 Dec 4.
- **fragSOL priced at 1× SOL + rent counted as invested (Dec 6,
  2026 audit):** the lister valued fragSOL at the SOL price (rate
  is 1.1493981 SOL/fragSOL — position understated ~13%, live
  $2,188.99 vs correct $2,516.48 at SOL $55) and the invested
  derivation counted account rent as principal: the first deposit
  tx's native delta was −3.43740804 SOL = 3.4 deposit + 0.03740304
  rent (3 created accounts) + fee, so invested printed 43.2530 SOL
  / $6,115.49 instead of 43.2156 / $6,106.28. Together they faked
  a NEGATIVE staking yield — the tell that exposed both bugs.
  Fixes: live = balance × fund-account redemption rate × SOL price
  (rate unreadable → UNPRICED, never 1×); native-SOL flows add
  back tx fee + created-account rent when the wallet is fee payer
  (deposit-cache key bumped to `sol_flow:v2:` so stale values are
  not reused).
- **LSTs are priced at redemption rate, never 1× underlying;
  token units ≠ underlying units.**

**Solend live — tx-history reconciliation (Dec 5, RESOLVED):** the
obligation's `depositedAmount` field is UNTRUSTED and is never used
as the live balance. Live shares come from the obligation's own tx
history: per reserve, cToken minted minus cToken burned,
attributed via the Solend deposit/withdraw instructions in each tx
(enum in this program version: 14 = deposit, 15 = withdraw;
instruction data is base58, accounts[2] is the reserve; the
cToken mint is the non-underlying mint whose total balance across
all accounts changed in the tx). Dec 5, 2026 a full tx-history
investigation proved the field stale in both directions: the
Sep 25, 2025 router-mediated withdrawal duplicated one USDC entry
(phantom 19,883,960,604 shares — the "second USDC deposit" never
existed), and u64::MAX withdrawals left stale entries for
positions fully withdrawn Sep 10–14, 2025 (USDS $2,108.98, SOL.2
cUSDC $1,251.36, cSOL $165.30). The Dec 4 lister overstated
Solend live by ~$29,414 (live $42,555 vs corrected ≈ $16,666);
the invested figures were correct all along. Any mismatch between
depositedAmount and tx history prints as a warning; if the tx
history cannot be fetched, the row is unpriced and the note says
exactly what is unverified — never silently fall back to
depositedAmount.

**Value-diff attribution (Dec 6, 2026 — the syrupUSDC call):** a USD
value is price × balance. When a live value differs from a recorded
value, NEVER attribute the difference to price without verifying the
token balance is unchanged. The Dec 6 re-audit blamed a +$78.66
syrupUSDC diff on a "stale price" ($1.19 vs $1.20) — wrong: the
position was ON WITHDRAWAL, the balance had changed, and the balance
read had failed (all public RPCs 403). Rules: (1) a diff is a price
diff ONLY if the balance is read live and matches the recorded
balance; (2) if the balance cannot be read, the diff is UNATTRIBUTED
— report "cause unknown: balance unverified", never guess a cause;
(3) a position in withdrawal / pending redemption is the FIRST
hypothesis for a balance change, not price — check the withdrawal
queue / pending state before any price claim; (4) a hedged note in
an audit ("balance change not excluded") must be carried into the
user-facing answer as uncertainty, never upgraded to a confident
cause.

**User flows between snapshots (Dec 6, 2026 — the real syrupUSDC
mistake):** the rule above fixed the price-vs-balance wording, but
the actual error was deeper: the audit compared two snapshots as if
nothing happened between them, while the user had ALREADY withdrawn
money from the position. The diff was his own action, not a data
error. Rules: (1) before attributing ANY live-vs-recorded
difference, check for flows between the two timestamps — the
wallet's recent txs (deposits/withdrawals), the protocol's
withdrawal queue / pending-redemption state, and the user's own
stated actions in chat; (2) a user-stated withdrawal/deposit is a
FACT — never re-derive it from prices, and never report a position
as intact after the user said he withdrew; (3) if the on-chain read
is blocked (RPC 403 etc.), the user's statement stands and the row
is marked "balance unverified, user reports withdrawn", never
reverted to the old figure.

**Name wallet + chain on every zero (Dec 6, 2026):** never report
"USDC zero" / "wallet empty" without the wallet label AND chain in
the same sentence. Dec 6 the user heard "USDC zero" ~five times
(L3 Ethereum, Maple syrupUSDC still held there — NOT queued;
the Dec 6 request went from the wrong Base wallet) while his app showed
B3 USDC $8,643.49 — unnamed zeros read as missing money and cost a
correction round. Same for any balance quoted to disambiguate two
wallets holding the same token.

**Stuck positions — dig into WHY (Dec 6, 2026):** a stuck position
(balance > 0 but withdrawable = 0, no instant redeem, or in transit
with no arrival) is never just noted as "it's there". Dig into WHY
it is stuck, WHY it cannot be retrieved, and WHAT it is waiting for:
read the news about the protocol/bridge incident, check the
protocol/bridge status (paused? halted chain? no liquidity? claim
window?), and find the retrieval path if one exists. Only when
retrieval is established IMPOSSIBLE is the position written off as a
realized loss — the rule is "stuck IRREVERSIBLY = loss", not "stuck
= loss". The two cases this rule was written for: the exmUSDC vault
(stuck because the vault's assets are locked in defaulted markets,
withdrawable 0, waiting on loan repayments / liquidity) and the USDR
LayerZero bridge (stuck because it was sent after the destination
chain halted — what it waits for is the open question). Each stuck
position needs its WHY answered in the report, with sources.

**RPC User-Agent (Dec 6, 2026):** public EVM RPCs (publicnode,
llamarpс, 1rpc, cloudflare-eth, drpc, blastapi) sit behind Cloudflare
edges that block/close requests carrying Python's default
`Python-urllib/*` User-Agent (403 / connection closed) — intermittently.
Requests with any other UA work (the scripts' `crypto-portfolio-sentry/1.0`,
curl, browser — verified Dec 6 09:28–09:29). NEVER call an RPC with bare
urllib and no User-Agent header; always set one. A 403 from an RPC is a
UA/filter issue until proven otherwise, not a permissions problem and not
proof the chain is down — retry with an explicit UA before concluding
anything.

**Maple correction (Dec 4):** the earlier "Maple shrank ~15%"
claim was a units error — it compared the Sheet's USD value
against the live syrupUSDC token count. In USD terms both Maple
positions GREW: L3 $9,005.84 deposited → $9,359.75 then; B3
$8,223.10 → $8,596.08 then. SUPERSEDED Dec 5–6, 2026: B3 exited
Maple (USDC settled Dec 5); L3 syrupUSDC is still held on
Ethereum and NOT in a withdrawal queue (Dec 6 request sent from
the wrong Base wallet queued nothing).

### Exact API calls per chain (all keyless, stdlib only)

**EVM — registry + discovery.** Publicnode RPCs
(`ethereum.publicnode.com`, `base.publicnode.com`,
`optimism.publicnode.com`, `arbitrum-one.publicnode.com` —
eth_call balanceOf WORKS from this VM with an explicit
User-Agent, intermittently; see RPC User-Agent rule). `eth_call`
balanceOf over the verified contract registry in the script
(USDC/USDT/WETH/stETH/sUSDe/syrupUSDC/fUSDT/MORPHO/cbETH on
Ethereum; USDC/eUSD/sUSDe/syrupUSDC/MORPHO/cbETH/cbBTC on Base;
OP on Optimism; cbBTC/USDC/USDT/WETH/WBTC/ARB on Arbitrum —
added Dec 7, 2026, contracts verified live that day; before
that the Arbitrum cbBTC wallet was invisible to the lister even
though Morpho/Merkl already scanned chain 42161) plus native
`eth_getBalance` per chain (kept only if > $1). Verified contract
addresses, Dec 4: eUSD Base
`0xCfA3Ef56d303AE4fAabA0592388F19d7C3399FB4` (18 dec; Dec 4 Merkl
print $0.9984 is dated reference only, never a fallback); fUSDT Ethereum
`0x5c20b550819128074fd538edf79791733ccedd18` (6 dec — resolved from
the wallet's own Blockscout token transfers, Dec 4).
**Rabby** `GET https://api.rabby.io/v1/user/token_list?id=<wallet>&is_all=true`
is the discovery layer for anything the registry misses — best
effort: Rabby returns `[]` or 429s from this VM (verified Dec 4),
so it currently contributes nothing and the registry carries the
load (majors + known dust: LINEA/STRK/PAXG/POL on Ethereum, cbBTC
on Base). A failure is non-fatal.
**Morpho** `POST https://api.morpho.org/graphql`
`userByAddress(address, chainId)` on chains 1, 8453, 42161, 10, 137
→ vaultPositions (shares, assets, assetsUsd) + marketPositions
(borrows, healthFactor). GraphQL retires 2027-01-31.
**Hyperliquid** `POST https://api.hyperliquid.xyz/info`:
`spotClearinghouseState` (spot balances), `clearinghouseState`
(perps: szi, marginUsed, unrealizedPnl, liquidationPx),
`userVaultEquities` + `vaultDetails` (HLP equity + APR).
**Merkl** `GET https://api.merkl.xyz/v4/users/<addr>/rewards?chainId=<id>`
— returns a LIST of chain objects (not a dict); claimable rewards.

**TON — TonAPI v2, keyless.** `GET https://tonapi.io/v2/accounts/{address}`
→ balance in nanoTON. `GET .../jettons` → jetton balances with
symbol, raw balance, decimals, `verification`. **Storm vaults**
`GET https://api5.storm.tg/api/vaults` → per vault `rate` (÷1e9),
`apr.year`, `config.asset.name`, `config.lpJettonMaster` — matched
by LP jetton master to price USDT-SLP (rate × $1) and TON-SLP
(rate × TON price). TON price: CoinGecko `the-open-network`.

**Solana — public RPC, keyless.** `getBalance` → lamports.
`getTokenAccountsByOwner` on **BOTH token programs** — SPL
`TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA` AND Token-2022
`TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb`. Querying only SPL
once hid fragSOL (39.807133, Token-2022 account) and faked a "sold"
claim — never query one program alone. SPL prices: DefiLlama coins
`https://coins.llama.fi/prices/current/solana:<mint>` (Jupiter price
API returns nothing from this VM). **fragSOL redemption rate:**
`getAccountInfo` on the Fragmetric fund account
`3TK9fNePM4qdKC4dwvDe8Bamv14prDqdVfuANxPeiryb` (the fragSOL mint
authority; program `fragnAis7Bp6FTsMoa6YcH8UffhEw43Ph79qAiK3iF3`),
base64 + dataSlice 0..216. Layout from the published restaking IDL
(fragmetric-labs/solana-anchor-go): discriminator
`[49,104,168,214,134,180,173,154]` @0, `receipt_token_mint` @120
(must equal the fragSOL mint), `one_receipt_token_as_sol` u64 LE
@200 = lamports per whole fragSOL (verified Dec 6, 2026:
1,149,398,100 = 1.1493981, matching a live third-party mint Dec 4;
Sanctum's API returns UNSUPPORTED_LST for fragSOL, DeFiLlama has no
price). Rate unreadable or account validation fails → row UNPRICED
with the reason, never priced at 1× SOL. **Solend obligations (Save):**
`getProgramAccounts` on `So1endDq2YkqhipRh3WViPa8hdiSpxWy6z3Z6tMCpAo`
with memcmp offset 42 = wallet. An obligation holds up to 10
deposit entries, stride 88 bytes from the first reserve at offset
204 (amount = u64 LE at reserve+32) — the July Sheet and the Dec 4
stablecoin audit both read only entry 0 and missed the rest (a
SOL deposit, a second obligation in USDS, and SOL.2's USDC
deposit). Each entry's reserve is identified by its liquidity mint
(bytes 42..74 of the reserve account): USDC
`EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v`, SOL
`So11111111111111111111111111111111111111112`, USDS
`USDSwr9ApdHk5bvJKMjzff41FfuX8bSxdKcR81vTwcA`. Entries price at the
LIVE `cTokenExchangeRate` from `GET
https://api.solend.fi/v1/reserves?scope=all&deployment=production`
(keyless, keyed by `reserve.pubkey`; verified Dec 6, 2026:
main-market USDC 1.319353, SOL 1.197442, USDS 1.152481 — the
July-implied 1.302 and par 1.0 floors are retired; rate
unreadable/implausible → row UNPRICED). Full obligation address,
verified Dec 4: `97TxAXVmzizjLpHMAoiP6A5UMf76qRiv1dBqozJ9gU4k`.
**Live shares NEVER come from `depositedAmount`** — that field is
provably stale (Dec 5: one phantom duplicate USDC entry, three
stale entries for fully-withdrawn positions). Live shares are
reconciled from the obligation's tx history per reserve (cToken
minted − burned, attributed via the Solend 14/15 instructions);
any mismatch prints as a warning, and unverifiable history prints
an unpriced row, never a depositedAmount fallback. See the Solend
note in "Bugs found by the first live run".

### Cleanup rules (from defi-accountant)

Drop zero-balance positions. SOL token balance > 0, native SOL >
0.001, TON jettons > 0.001, Solend tx-history shares == 0 skipped
(a stale on-chain entry with 0 tx-history shares is a closed
position, not a live one — it is noted, not listed), blacklist /
spam tokens ignored (e.g. FROZEN GRAM, GRAM Unlock, $BLUM, TSLA on
TON; the homoglyph "ՍꓢⅮТ" poison token and dust "1"/"FAM"/"PAP"/
"PORT" on EVM). EVM native balance kept only if > $1.

### Yield column

Current APR only where a protocol exposes it keyless; never invent
a rate — unknown prints n/d with the source:
- HLP: `vaultDetails` apr (fraction → %; verified 12.28–12.30% Dec 4).
- Maple syrupUSDC, sUSDe, Fluid fUSDT, stETH, Save USDC: DefiLlama
  yields `https://yields.llama.fi/pools`, largest-TVL pool per
  (project, symbol), fetched live each run. Dec 4, 2026 snapshots
  (maple USDC 5.30%, ethena-usde SUSDE 5.09%, fluid-lending USDT
  4.84%, lido STETH 4.39%, save USDC 4.48%) are provenance only —
  STALE, never quote as current (the >7-day rule).
- Storm SLP: the Storm vaults API `apr.year`, live each run
  (Dec 4 snapshots USDT-SLP 3.89%, TON-SLP 8.76% — stale).
- Morpho vault APY: n/d from GraphQL/REST alone (GraphQL `netApy`
  returns 0, REST has no APY field — verified Dec 4). A UI headline
  APY is never quoted unsplit: it is base lending rate + incentives
  (see "Incentives and headline APY" below), and realized APY comes
  from share-price change + incentives actually received.
- Wallet USDC/USDT, perps, LP tokens, dust: n/d.

### Risk column — real risks only, no noise

The risk column wires each row to the checks that cover it — it
does not duplicate alert logic, and it prints NOTHING generic. A
row prints "—" unless one of these fires:

- **Live checks, recomputed from the watch.py state baselines:**
  USDC/USDT/eUSD outside $0.98–$1.02 → "DEPEG: $X.XX";
  syrupUSDC/sUSDe down >2% vs yesterday → "NAV −X% vs
  yesterday"; stETH/ETH (or cbETH/ETH) ratio < 0.98;
  Morpho share price down >1% vs yesterday; HLP equity down
  >2% vs yesterday; a perp's liquidation price (from the
  Hyperliquid state itself).
- **Structural flags (documented, ongoing):** syrupUSDC →
  "Maple self-lending (Bitquery Nov 2026: 70% of loans to
  affiliates)"; eUSD → "basket 50% Morpho exposure (Gauntlet
  vaults)".
- News-driven risks surface via the daily news scan, not this
  table.

The table has NO class column. The owner's stablecoin keep-list
(Dec 4, 2026 voice: KEEP = USDC, USDT, eUSD only; everything else
synthetic gets listed, then closed) lives in the stablecoin audit
(`~/workspace/goals/broken-story-watch-for-defi-positions/hidden_files/1inch-stablecoin-audit.md`
— the audit lists the close total; the owner may carve receipt
tokens out on review). His definition of synthetic: "a stablecoin
based on trading/hedging" — by that definition only sUSDe is a
true synthetic; the receipt tokens (syrupUSDC, fUSDT, cUSDC,
jUSDC, exmUSDC) are NOT hedge synthetics, but they are still on
the close list.
**eUSD identity, on every eUSD row:** the owner's eUSD is Reserve
Protocol "Electronic Dollar" (Base
`0xCfA3Ef56d303AE4fAabA0592388F19d7C3399FB4`) — a basket of
yield-bearing USDC/USDT derivatives (~65% USDC / 25% USDT / 10%
PYUSD). His belief (USDC+USDT inside) is CORRECT (verified Dec 4 by
the audit subagent via Base RPC + Reserve docs). Lybra eUSD is a
DIFFERENT token (his balance 0) — never call his eUSD Lybra, and
never cite Lybra docs for it. Watch: the new basket carries 50%
Morpho exposure (Gauntlet vaults).

**ERC-4626 exit gate (Dec 5, 2026):** for every verified-4626 vault row
(Ethereum syrupUSDC, sUSDe, fUSDT; Morpho vaults via check_morpho),
positions.py reads `maxWithdraw(wallet)` on-chain. If it is 0 while the
balance is > 0, the risk column prints "NO INSTANT REDEEM: maxWithdraw 0".
The interface can be fully present while the exit is gated to zero —
Morpho exmUSDC proved it Dec 5 (`maxDeposit = maxMint = maxWithdraw =
maxRedeem = 0`, `withdrawable_assets` 0). A 0 is a flag, never an error
and never a reason to drop or reprice the row; an unreadable call is a
note, not a flag. Base syrupUSDC/sUSDe are bridged tokens, NOT 4626 on
Base — never call maxWithdraw on them. Full 4626 method (detection,
selectors, the Beefy non-4626 ABI) lives in the protocol-exposure-scan
skill. Note (updated Dec 6, 2026 audit): the lister DOES price
Ethereum 4626 receipts (syrupUSDC/sUSDe/fUSDT) at on-chain
`convertToAssets` NAV × underlying price — market price is labelled
fallback only (CoinGecko printed syrupUSDC $1.20 vs NAV 1.196668).
The 4626 read adds both the NAV price and the exit-gate flag.

### Accounting rules — Dec 6, 2026 article audit

The Dec 6 article audit found one error class repeated five ways:
a figure computed on the wrong basis, shipped without its basis or
date. The user caught it by common sense ("why is Solana staking
yield negative?"). These rules are now mechanical where possible
(positions.py `validate()` prints VALIDATION lines into NOTES) and
binding on every write-up built from this skill's output:

- **Receipt tokens price at live redemption/NAV rate, never par,
  never proxy, never static.** Sweep result (Dec 6, 2026):
  syrupUSDC/sUSDe/fUSDT (Ethereum) = on-chain ERC-4626
  `convertToAssets` NAV × underlying (1.196668 / 1.261921 /
  1.220153 — CoinGecko market was $1.20/$1.26, fallback only,
  labelled); fragSOL = Fragmetric fund-account rate; Solend
  cUSDC/cSOL/cUSDS = Solend API `cTokenExchangeRate` per reserve
  pubkey (main market 1.319353 / 1.197442 / 1.152481 — the July
  1.302 and par 1.0 floors are retired; cSOL's rate now multiplies
  the SOL price, the old code dropped it); Storm SLP = Storm API
  redemption rate, preferred over TonAPI's jetton price; HLP =
  vaultDetails equity; Morpho = GraphQL assets/assetsUsd (par
  fallback labelled, never silent); stETH/cbETH/bridged Base
  syrupUSDC+sUSDe/jlUSDS = market price with source + fetch date
  in NOTES; Veranta jUSDC = contract unresolved, DeBank only,
  never priced from DeBank NAVs. Rate unreadable → row UNPRICED
  with the reason. The undated static eUSD $0.9984 fallback is
  deleted.
- **Every external figure carries source + date; >7 days = STALE.**
  DeDust "zero fees in 24h" was a July API snapshot shipped in
  December (actual fees +11.7%). positions.py records price
  sources with fetch dates in NOTES and labels CoinGecko/
  DeFiLlama figures whose own timestamps are >7 days old STALE.
  A figure with no date is not quotable as current.
- **Yield comparisons are annualized, always.** Four "low yield"
  exit reasons compared total % over the holding period against
  an annual T-bill rate; annualized, those positions beat
  T-bills. Any yield % quoted next to a bond/T-bill rate is
  annualized, with the holding period printed beside it.
- **Whole-position denominator.** Realized/unrealized % include
  partial exits and partial withdrawals (Solend +2.5→+2.8%,
  Fluid +2.4→+2.3%, EVAA +0.5→+1.0% after correction). A
  remainder-only % is labelled as such, never presented as the
  position's return.
- **Aggregates are recomputed from rows at delivery.** Intro/
  total figures carried from an earlier draft shipped stale
  (realized +2.4% predated the exmUSDC write-off and Fluid exit;
  correct +0.1%). Any total, average, or verdict line is
  recomputed from the final rows in the same pass that ships it.
- **Perp-vault classification.** Storm/HLP/Veranta publish no
  fee-vs-trader-P&L split: Yield = net pool result, Price =
  external token price only, stated in the definition wherever
  the split is printed. Never narrate a net figure as "the pool
  lost/won to traders" — Storm USDT-SLP −1.8% was pool +7.7%
  minus a FIVA strip −9.5%.
- **One position, one row.** The TON token row duplicated Storm
  TON-SLP. positions.py flags same-wallet raw+receipt pairs
  (TON/TON-SLP, ETH/stETH, ETH/cbETH, SOL/fragSOL, SOL/cSOL);
  any write-up counts that price exposure once.
- **Common-sense sign check before delivery.** Negative staking
  or lending yield, identical percentages on unrelated rows
  (ETH/TON both −70.8% — verified coincidence, both recomputed),
  and yield magnitudes vs holding period are verified, not
  shipped. positions.py flags negative staking claim-vs-invested
  (underlying units) and negative stable-lending USD return as
  VALIDATION RED FLAG lines; a flag is investigated and explained
  (depeg / collateral / strip / denominator) before the figure
  is quoted anywhere.

## Incentives and headline APY (Dec 7, 2026 Morpho miss)

The Dec 7 audit found the mirror image of the Dec 6 error class:
yield that existed but never reached the row. Morpho pools showed
headline rates of 5–10% at entry, realized share-price yield came
out far lower, and the first explanation was abstract ("rates
float") because incentives had not been booked per pool at all —
then a reward-token count was read as a USD amount. Rules:

- **Headline APY is always split: base rate + incentives.** A UI
  rate is never quoted as one number. Print base lending/staking
  rate, incentive rate, and the incentive token/campaign end date
  separately. If the split cannot be sourced, the headline is n/d,
  not a yield claim. Excess over T-bills that is incentives is
  token/campaign risk, not pool earnings.
- **Incentives belong to the pool row that earned them.** Every
  position row (Sheet, article, report) carries its incentives:
  claimed, claimable/unclaimed, and pending, each labelled.
  Realized APY per pool = (share-price/NAV gain + incentives
  received) over time-weighted capital. A rewards total floating
  in a NOTES line while pool APYs exclude it understates every
  pool — the Dec 7 miss. Compensation for a loss is the one
  exception: it stays linked to the loss (below), never blended
  into pool yield.
- **Token units are not USD.** A reward balance/count is tokens
  until multiplied by a dated price. Never carry a token count
  into a USD total, an APY, or a sentence with a `$`. State units
  on every reward figure: raw units → token amount (÷10^decimals)
  → USD at a named price/date. Same class as receipt-token units
  ≠ underlying units.
- **Price rewards at claim date for yield; price move after claim
  is Price PnL.** Yield leg = token amount × price on the claim
  (or accrual, if unclaimed and marked) date. Holding the reward
  token afterwards is a separate price exposure. Pricing old
  claims at today's price rewrites history in both directions.
- **Floating rate: average over the holding period, per pool.**
  "The rate floats" is not an explanation. For each pool print:
  rate at entry, time-weighted average rate while held (from rate
  history, not endpoints), realized share-price APY, and the gap
  attribution (rate decay, idle/unallocated capital at 0%,
  utilization, performance/management fees, incentive share).
  A chart of rate-over-time per pool with the average marked is
  the deliverable when the owner asks why realized ≠ headline.
- **Entry/exit dates + APY on every position.** No row ships
  without deposit date, withdraw/exit date (or "open, as of
  <date>"), holding days, and annualized APY — or n/d with the
  missing input named. APY denominator is time-weighted capital
  (partial deposits/withdrawals weighted by days), never just the
  first deposit. APR ≠ APY: state which, and convert before
  comparing with T-bills.
- **Check ALL reward sources before any total.** Merkl campaigns
  (per campaign/reason, claimed vs claimable vs pending),
  protocol-native incentives/points, vault-curator rewards,
  unclaimed balances in the protocol UI/API, expired/vesting
  rewards, and airdrops attributable to the position. One source
  returning zero does not close the search. List sources checked
  with the total.
- **A disputed total is rechecked, never defended.** When the
  owner says a figure looks too small/large ("there was clearly
  more"), treat it as a finding: re-pull every reward source,
  re-price at claim dates, and report what changed. Do not
  re-assert the old total with more words.
- **Same-class gaps to sweep every audit:** performance/management
  fees and gas/swap costs netted or not (state basis); idle cash
  drag inside a vault (allocated vs unallocated share); LP fees
  vs impermanent loss kept as separate legs; perp funding paid/
  received as its own leg, not buried in price PnL; rebasing
  tokens (balance grows) vs share-price tokens (rate grows) —
  counting both double-counts yield; points with no market price
  carried at $0 with a note, never at an invented price; reward
  tokens still locked/vesting marked illiquid, not live value.

### Pre-delivery checklist (positions, APY, totals)

Run before any Sheet/article/report delivery; every box or an
explicit n/d with reason:

- [ ] Every row: wallet + chain, entry date, exit date or open-as-of,
      holding days, annualized APY (APR/APY labelled).
- [ ] Headline rates split base + incentives, with campaign end dates.
- [ ] Incentives per pool: claimed / claimable / pending, in token
      units AND USD at claim-date prices; included in pool APY.
- [ ] All reward sources checked (Merkl campaigns, protocol-native,
      unclaimed, vesting/expired, airdrops) — sources listed.
- [ ] No token count anywhere carrying a `$`; decimals applied.
- [ ] Floating-rate pools: entry rate, holding-period average,
      realized APY, gap attributed (decay / idle / fees / incentives).
- [ ] Yield vs Price split on every row; reward-token price move
      after claim is Price, not Yield.
- [ ] Fees/gas basis stated; idle-capital share checked for vaults.
- [ ] Aggregates recomputed from final rows; totals = sum of rows,
      incentives included exactly once (not in row + NOTES).
- [ ] Owner-disputed figures rechecked from source, not defended.

## Loss + compensation reconciliation

When a position is hit by a depeg, bad debt or exploit, the loss and
any compensation are two legs of ONE event — recorded together, never
separately, never netted silently. The Dec 5, 2026 Resolv USR case is
the reference (full evidence: "Resolv USR loss (open)" in
`pnl-history-5y-2026-12-05.md`).

- **(a) A depeg / bad-debt loss is a realized exit row** — deposit
  minus what actually came back on-chain, with the incident link
  beside it. A loss is never invisible: if the position exited
  (withdrawal tx, $0 recovered, burn of a worthless receipt token),
  it gets an Exits-tab row like any profitable exit. If the position
  is still open, it is NOT an exit row — see (d).
- **(b) Merkl / compensation claims are income LINKED to the same
  incident** — record the campaign name/reason (`resolv-compensation`)
  and the incident beside the loss, with the claim date, or "unknown"
  (the Merkl API carries no timestamps — never invent one). A
  compensation is never booked as standalone profit and never netted
  silently against the loss: show deposit, recovered, compensation
  and net as separate figures.
- **(c) The P&L total always shows exits + compensation − losses in
  one table.** Realized exits, Merkl/compensation income, and open
  (unrealized) losses are three separate lines; the grand total states
  which basis it uses (cash-realized vs marked-to-zero on a stuck
  position). Never publish a single "total" that mixes a realized
  exit with a paper value.
- **(d) STUCK state: balance > 0 but withdrawable = 0** (or APY 0%
  with a balance) → flag STUCK, unrealized, not realized, not lost,
  with an escalation note (who to contact — curator / protocol).
  A stuck position's paper value is NOT live value: in Morpho,
  dead-market loans stay counted at face value in totalAssets, so a
  vault can print a healthy share price while nothing is withdrawable
  (exmUSDC, Dec 5, 2026: share price 1.0415 at deposit → 1.0648 now,
  withdrawable_assets 0, maxWithdraw 0 — the Resolv loss never hit
  the price, it presents as illiquidity). Never count a stuck
  position's paper value in a portfolio total without labelling it
  stuck.
- **(e) Merkl: claimed totals split by campaign.** The Merkl section
  of any P&L report lists claimed amounts per campaign/reason, with
  the Resolv compensation ($5,110.46 USDC, L3 Base, fully claimed)
  linked to the exmUSDC Resolv loss — not lumped into generic
  "rewards". Claimed incentives are booked on the earning pool's
  row/APY (Dec 7 rule above); a NOTES line may summarize them but
  must not be their only home, and the same dollars are never
  counted in both row and total (claimed tokens already sit in the
  wallet balances). Claimable is `amount − claimed` per token per chain,
  compared in raw integer units; `pending` is not claimable.

**Worked example (Resolv USR, Mar 22, 2026):** L3's ExtraFi XLend
USDC vault (`0x23479229e52Ab6aaD312D0B03DF9F33B46753B5e`, Base) —
deposit $10,000.00, 2025-10-24 (tx `0xdd8516c9…`, 9,601.44 shares);
Mar 22 the vault's USR/USDC market died (Gauntlet removed it Mar 31);
compensation $5,110.46 USDC claimed via Merkl (`resolv-compensation`,
fully claimed, re-verified live Dec 5, 2026); on-chain the vault is
still STUCK (paper ~$10,224, withdrawable 0). Cash basis if it
returns $0: −$4,889.54. The owner marked it REALIZED Dec 5, 2026
for the Sheet/article (exit = Merkl recovery, after investigating
WHY it is stuck — "stuck irreversibly = loss"); any future vault
recovery is then new income, never a silent un-write-off. Do not
count the stuck paper value in a live portfolio total.

### Trade history (1inch)

The owner's BTC/ETH buys go through his own wallets via 1inch, and
1inch transaction history is the source for verifying his trades.
The public developer API (`api.1inch.dev`) is key-gated: orderbook
by maker returns 401 without a key. Use **Blockscout `tokentx`
per chain** for fills (keyless, verified Dec 4):
`https://<chain>.blockscout.com/api?module=account&action=tokentx&address=<wallet>&page=1&offset=100`
— it also resolves unknown receipt-token contracts (fUSDT was found
this way). 1inch tokens list works but has no fUSDT.

**Open limit orders, address-only (verified Dec 7, 2026):** the
1inch web app's own proxy works without a wallet signature or API
key, but only from inside the page context. Load
`https://1inch.com/trade?mode=limit` in a browser, then in page
context: `GET https://proxy-app.1inch.com/v2.0/auth/token`, then
`GET https://proxy-app.1inch.com/v2.0/orderbook/v4.1/<chainId>/address/<wallet>?page=1&limit=100`
with `Authorization: Bearer <access_token>`. This returned the
live open order (items, remainingMakerAmount, makerBalance,
makerRate/takerRate, expiry in makerTraits). Notes: v4.0 returns
401, v4.1 is the app's current endpoint; the same token used from
curl outside the browser returned 401 (token is bound to the
browser context), and in-page calls intermittently 401 — retry in
a fresh page. A fake injected `window.ethereum` provider
(eth_accounts/eth_chainId, signing rejected) was not needed and
the app never called it in the test; address-only proxy reads are
the route. Balances via
`/v2.0/balance/v1.2/<chainId>/balances/<wallet>` also returned 200
in-page. Never sign or send anything for a read.

### Service-access lifehacks (verified)

- **Storm: perp margin is not SLP.** A wallet transfer into Storm
  with no SLP jetton back can be margin for an open perp position,
  not a lost/stuck stake. Check Storm's public API for open
  positions by wallet before booking it as SLP or a loss: position
  size, entry, margin and index price are readable keyless;
  `pnl`/`funding` fields may be stale zeros, so compute price PnL
  from size × (index − entry) and label funding excluded.
- **AsterDEX privacy blocker is exact, not "in-app only" vague:**
  public Aster RPC `aster_getBalance`, `aster_openOrders` and
  `aster_spotOpenOrders` return only `accountPrivacy: "enabled"`
  for a privacy-enabled account. Balance/positions are not
  readable keyless; any figure is a dated manual read, never live.
- **RPC 403 is usually the User-Agent, and RPCs flap.** Public EVM
  RPCs behind Cloudflare block Python's default `Python-urllib/*`
  UA (403 / connection closed, intermittent). Always send a custom
  UA; rotate endpoints with backoff; a live read is correct only
  at its timestamp — date it, and re-read before quoting.
- **Receipt/LST tokens price at redemption NAV, never 1×
  underlying and never par.** ERC-4626: `convertToAssets`;
  fragSOL: fund redemption rate; Storm SLP: vault rate. Token
  units are not underlying units. Rate unreadable → UNPRICED row.
- **Name wallet + chain on every balance and every zero.** A zero
  on one wallet/chain says nothing about the same asset elsewhere;
  report "USDC 0 on <wallet> / <chain>", never a bare zero.

### Known gaps of the lister (do not paper over)

- AsterDEX — in-app only, account privacy blocks keyless reads.
- Lighter — API returns empty; perps in-app only.
- jUSDC (Veranta junior tranche) — contract unresolved; DeBank only.
- Uniswap V3 NFT position #451323 — needs NPM reads; manual.
- Polygon POL staking + USDR — contracts unresolved; manual.
- DeDust / Coffee LP — priced via TonAPI (`currencies=usd` on
  the jettons request; Dec 4: DeDust LP $4,573.01, Coffee LP
  $1,384.65). Invested still n/d — LP deposit amounts need
  pool tx parsing.
- fragSOL — priced at the Fragmetric fund-account redemption rate
  (`one_receipt_token_as_sol` ÷1e9; verified Dec 6, 2026 =
  1.1493981 SOL). The rate updates periodically on-chain and the
  exit-queue fee is not deducted. Rate unreadable → row UNPRICED,
  never 1× SOL.
- fUSDT/syrupUSDC/sUSDe (Ethereum) — priced at on-chain ERC-4626
  `convertToAssets` NAV × underlying (Dec 6, 2026: fUSDT 1.220153,
  syrupUSDC 1.196668, sUSDe 1.261921); market price is labelled
  fallback only. Base syrupUSDC/sUSDe are bridged — market price,
  labelled.
- Solend exchange rates — LIVE from the Solend API
  `cTokenExchangeRate` per reserve pubkey (Dec 6, 2026 main
  market: USDC 1.319353, SOL 1.197442, USDS 1.152481; the earlier
  "API has no exchange-rate field" finding was wrong — the field
  exists). API down or rate implausible (dead markets print
  10000+ at supply ~0) → row UNPRICED, never the retired July
  1.302 / par 1.0 floors. An obligation holds up to 10 deposit
  entries — read them all, not just entry 0.
- Solend live (Dec 5 fix): live shares are derived from each obligation's tx history (cToken minted − burned per reserve), never from depositedAmount — that field is stale: a Sep 25, 2025 router-mediated withdrawal duplicated one USDC entry (phantom 19,883,960,604 sh) and u64::MAX withdrawals left stale entries for positions fully withdrawn Sep 10–14, 2025 (USDS $2,108.98, SOL.2 cUSDC $1,251.36, cSOL $165.30). The Dec 4 lister overstated Solend live by ~$29,414; corrected live ≈ $16,666 (97Tx cUSDC only). Mismatches print as warnings; unverifiable history prints an unpriced row, never a depositedAmount fallback. **Null-fetch hole (Dec 5, 2026 follow-up fix):** a `getTransaction` returning a null result was silently skipped without counting as a failed fetch, so an incomplete history passed as verified — one full run dropped the Sep 10, 2025 deposit tx and printed the live $16,666 cUSDC position as $0 ("stale entry"). A null result now counts as a failed fetch (verified=False → unpriced row). A standalone re-derivation the same evening returned the exact correct 12,800,195,893 shares, so the derivation itself is sound; the hole was fetch accounting only.
- Morpho exmUSDC invested — the daily lister still has no paginated
  Base tokentx (Blockscout 403). Realized yield, including the
  Merkl compensation, is the History audit, which falls back to
  Rabby history instead of stopping on that 403.
- TON-SLP invested — n/d (TonAPI TON-SLP history returns only 3
  transfers netting to 0 — mints not visible; check in the Storm
  app). DeDust / Coffee LP invested — n/d (LP deposit amounts
  need pool tx parsing).
- CAKE / AERO / SEAM / EXTRA / PENDLE / GRAIL / LIT dust — contracts
  not in registry; Rabby returns [] from this VM.
- DeBank is EVM-only (Solana/TON addresses rejected as "incorrect
  address" — verified Dec 4). Never use DeBank for SOL/TON. DeBank
  also misprices receipt tokens (sUSDe $1.00 vs $1.26 live,
  syrupUSDC $1.00 vs $1.19 live) — never use DeBank for NAVs.

## Layer 2 — the news scan (script surfaces, agent judges)

The news feed is not "search the web". It is these exact sources,
in this order. `scripts/news.py` fetches all of them and prints the
items that smell like a broken story; the agent then reads the
matches and decides.

The news scan already covers Maple incident stories — the Nov 20-23,
2026 Bitquery self-lending story ran before this daily cron existed
(Dec 4), which is why it was missed then; going forward the Google
News RSS + Protos feeds above catch that class of story.

### Sources (all keyless, verified by fetching 2026-12-04)

1. **Google News RSS** — one search URL per protocol (primary feed):
   `https://news.google.com/rss/search?q=<query>&hl=en-US&gl=US&ceid=US:en`
   - Maple: `Maple Finance OR syrupUSDC`
   - Fluid: `Fluid protocol OR fUSDT OR Fluid DEX`
   - Morpho: `Morpho DeFi OR Morpho Labs`
   - Ethena: `Ethena OR sUSDe`
   - Lido: `Lido stETH OR Lido Finance`
   - Reserve: `Reserve Protocol OR eUSD stablecoin`
   - Hyperliquid: `Hyperliquid HLP OR Hyperliquid vault`
   - Solend: `Solend OR Save finance Solana lending`
   - Storm: `Storm Trade TON OR Storm vault SLP`
   - DeDust: `DeDust DEX TON`
   - Veranta: `Veranta OR Avantis junior tranche jUSDC`
   - AsterDEX: `AsterDEX OR Aster DEX`
   - Lighter: `Lighter DEX perps`
   - Fragmetric: `Fragmetric fragSOL`
   (Dec 7, 2026 audit: the last eight held protocols previously
   had no news feed at all. Beefy/Seamless/Velodrome remain
   uncovered — historical only.)
   Note: Google News RSS rate-limits bursts (429 on one feed during
   testing) — the script tolerates single-feed failures.
2. **CoinTelegraph RSS**: `https://cointelegraph.com/rss`
3. **Protos RSS**: `https://protos.com/feed/` — Protos broke the Maple
   self-lending and Resolv stories; check it first when the others
   are quiet.
4. **DeFiLlama hacks feed**: `https://api.llama.fi/hacks` — every
   recorded DeFi hack, matched by whole word against Maple / Fluid /
   Morpho / Ethena / Lido / Reserve / Hyperliquid / Solend / DeDust /
   Veranta / AsterDEX / Fragmetric (see `scripts/news.py`; generic
   words storm/lighter/save/aster are deliberately not aliases). Hack-only:
   it never catches defaults, self-lending, depegs or withdrawal
   freezes. No per-hack URL in the feed, items link to
   https://defillama.com/hacks.
5. **browser.search, news vertical** — for anything the RSS feeds
   miss, and for CoinDesk coverage. Exact queries: `Maple Finance
   syrupUSDC default`, `Fluid protocol bad debt`, `Morpho bad debt
   exploit`, `Ethena sUSDe depeg`, `Lido stETH depeg`,
   `Reserve eUSD depeg`. CoinDesk RSS is NOT fetchable by script (429 /
   Vercel checkpoint) — use browser.search for it.
6. **Protocol X accounts via social.search** (official incident posts):
   `@maplefinance`, `@0xfluid`, `@MorphoLabs`, `@ethena_labs`,
   `@LidoFinance`. Check these when an RSS item is vague — the
   protocol's own post settles whether withdrawals or lending are
   actually affected.

### scripts/news.py

```bash
python3 scripts/news.py [--hours 720]
```

Fetches every feed above, keeps items from the last `--hours` hours
(default 720 — 30 days), and prints the ones whose title/description contains
an incident word: hack, exploit, default, depeg, bad debt, pause,
freeze, investigation, withdrawal, liquidation, insolvency, breach,
attack, vulnerability, halt, suspend, shortfall, loss. For the
general feeds (CoinTelegraph, Protos) the item must also name a
watched protocol. The DeFiLlama hacks feed is matched separately, by
whole word against the protocol aliases — substring matching
false-positives on "Fluidkey", "Superfluid" and "Solido Cash".
Output is one line per candidate:
`[feed] date — title — link`. Exit 0 unless every feed failed.
Verified 2026-12-04: with `--hours 720` it surfaced the real Fluid
DEX pause stories (Nov 26–29) and nothing else; the hacks matcher
was verified over 3.5 years to catch "LeadBlock's Morpho Blue
Market" (Oct 2024) and "Fluid Lending" (May 2026) and none of the
three trap names.

**Window (Dec 5, 2026): the daily scan covers the last 30 days.**
RSS feeds only return what they still carry — verified Dec 5, 2026:
a 720h run surfaced the Fluid DEX-pause stories (Nov 26–29) but NOT
the Maple self-lending stories (Nov 20–23), so the effective RSS
reach is ~7–10 days, not 30. The DeFiLlama hacks feed is
full-history, so the month window works fully there. For a true
30-day context the agent also runs the browser.search queries
(source 5 above) as a monthly sweep. **Dedup:** with a 30-day window
the same items resurface every day — check the recent daily logs
(`~/memory/YYYY-MM-DD.md`) and alert only on items not already
reported; already-covered items are context only, never re-alerted.

### Judgment — alert vs no alert

The script surfaces; the agent decides. Concrete examples:

ALERT (concrete event breaking a watched story):
- "Maple borrower X defaults on $Y of syrupUSDC loans"
- "syrupUSDC depegs / NAV falls", "Fluid takes $Xm bad debt",
  "Fluid pauses withdrawals / lending", "sUSDe depegs",
  "stETH/ETH breaks below 0.98", "Morpho market exploited",
  "Ethena reserves short", "Reserve eUSD loses peg".

NO ALERT (noise — read it, do not send it):
- "Maple launches a new pool", "Fluid APY rises/falls",
  "Ethena partners with X", "Lido TVL grows", "syrupUSDC supply up",
  price commentary, listings, conference talk.
- A headline that only mentions a hack *near* a protocol ("Ethena
  drops amid hack") without the protocol itself being hit — verify
  before alerting.

One short alert per event, with the source link and what it means
for the position. Silent on clean days.

## Reused from DefiAlerts (read-only audit, 2026-12-04)

Source: `dzianisv/DefiAlerts` (Telegram bot @cryptoscamalert_bot,
dormant since Aug 2026). Audited file by file; nothing was copied,
the reusable logic was re-implemented in stdlib Python.

REUSED:
- `src/news.ts` — DeFiLlama hacks feed → `scripts/news.py`.
  Matching fixed to whole-word (see above).
- `worker/checks.py` utilization threshold 0.90 → `scripts/watch.py`
  prints max market utilization (never alerts).
- `src/discover.ts` Morpho GraphQL `userByAddress` →
  `scripts/discover.py` (optional helper: pass wallet addresses as
  CLI args, never hardcoded).

NOT REUSED, and why:
- `src/check.ts` / `worker/checks.py` oracle-divergence (oracle
  price vs a real Uniswap V3 pool quote): needs a working Ethereum
  RPC plus web3/viem, retries and a depth gate. Three public RPCs
  tested from this VM on 2026-12-04 — ethereum.publicnode.com,
  cloudflare-eth.com, eth.llamarpc.com — all time out or 403.
  The pattern stays valid for DefiAlerts' own worker (configured
  RPCs); it cannot be a keyless daily check here. See Manual checks.
- DeFiLlama prices (`coins.llama.fi`) as the market side of any
  divergence check: MUST NOT be used. DefiAlerts' own backtest
  proves it — for yield-bearing tokens DeFiLlama derives the price
  from the redemption/exchange rate, the same construction the
  oracle uses, so the two agree to ~0.0086% and 25,984 live samples
  produced ZERO fires at the 3% threshold. It is a sanity input
  only, never the market price. (watch.py already uses it only as
  a fallback for the stETH/ETH ratio, where both legs come from the
  same feed — that use is fine.)
- `src/discover-aave.ts` / `discover-uniswap.ts`: need on-chain RPC
  reads (Aave DataProvider, Uniswap NPM). Same RPC problem as
  above; and DefiAlerts' own Uniswap USD value is a $1 placeholder
  ("exact USD is hard without sqrt price math").
- `bot.ts` / `worker/main.py` / `k8s/` (multi-user Supabase bot,
  p0 5-min / p1 hourly / p2 daily tiers): a deployment model, not a
  skill — crypto-portfolio-sentry is a daily cron by design, and the owner is
  the only user.
- `worker/checks.py` T-bill check (yield vs FRED DGS3MO): yield
  competitiveness, not a story break — out of scope.

## Manual checks (what the scripts cannot do — explicit)

Run these only on the stated trigger, not daily:

1. **Receipt-token secondary-market price** (syrupUSDC, sUSDe,
   eUSD). Trigger: the scripted NAV disagrees with another source,
   or once a week. Where: Uniswap info / DEX Screener / Curve for
   the token's pool. What: confirm the pool EXISTS and has real TVL
   before trusting its price — a thin pool's quote is not a market
   price (DefiAlerts observed a 76%-impact tier pricing wstETH at
   $39 instead of $2,362). Why manual: pool reads need web3/viem +
   a depth gate; publicnode eth_call itself works intermittently
   with an explicit User-Agent (Dec 6 rule) — a 403 is a UA/filter
   issue first, not proof the RPC is down.
2. **Maple withdrawal queue.** Note: L3 syrupUSDC was still held,
   NOT queued, as of Dec 6, 2026 — check the queue only after a
   withdrawal request from L3 Ethereum itself. Trigger: watch.py prints max
   utilization >0.95 for 3+ days, or news mentions redemption
   delays. Where: Maple app / Dune syrupUSDC queue dashboard. What:
   queue length in hours/days; median was 45h on Oct 31, max 30
   days is not guaranteed.
3. **Aave / Uniswap v3 positions** (if the owner ever holds them).
   Trigger: a new position appears. Where: DeBank profile per
   wallet. Why manual: needs NPM/position-manager decoding; no
   keyless script (plain eth_call via publicnode does work).
4. **eUSD peg.** Trigger: any Reserve news, or monthly. Where:
   Reserve app / CoinGecko `electronic-usd`; the contract is Base
   `0xCfA3Ef56d303AE4fAabA0592388F19d7C3399FB4` (Dec 4 Merkl print
   $0.9984 is dated reference only, never a fallback) — and the
   unified lister reads the balance
   via eth_call. (Not Lybra: Lybra eUSD is a different token.)
   The news scan remains the primary cover for a peg break.

## Known gaps (do not paper over)

- DeBank misprices receipt tokens (sUSDe at $1.00 vs $1.26 live,
  syrupUSDC at $1.00 vs $1.19 live) — never use DeBank or Rabby for
  NAVs. `api.debank.com` is not called. Rabby's public
  `all_history_list` is allowed as a transfer history fallback
  (EVM only; Solana and TON stay on their own RPCs). A Rabby
  per-transfer price may price a reward token at claim time. It
  is never a vault share price.
- eUSD: Reserve Protocol Electronic Dollar IS CoinGecko
  `electronic-usd` (the "eusd" id is an unrelated microcap — never
  use it; it once printed $0.00001 and faked a depeg). Lybra eUSD is
  a different token; the owner's eUSD is Reserve, basket ~65% USDC /
  25% USDT / 10% PYUSD, belief CORRECT.
- The pool-price cross-check (DefiAlerts' oracle-vs-pool pattern)
  is NOT scripted: it needs web3/viem + a depth gate, not just an
  RPC. (Correction Dec 4: publicnode eth_call DOES work from this
  VM — the earlier "public RPCs time out" finding was
  method/endpoint-specific. The pattern is still unscripted because
  of the tooling, not the RPC.)
- DeFiLlama prices must never be used as an independent market price
  (redemption-rate-derived — see Reused from DefiAlerts). Exception:
  valuing a receipt token's own USD (jlUSDS, sUSDe) from its
  redemption rate is correct — the rate IS the value; it is only
  forbidden as the market side of a divergence check.
- Morpho GraphQL retires 2027-01-31 — move the vault check to the
  REST `/state` endpoint before then.
- News judgment is the agent's; the script cannot catch a story that
  breaks without moving a price yet.
- Lister gaps (positions, pools, yield, risks): see "Unified
  listing" — AsterDEX, Lighter, jUSDC contract, Uniswap V3 NFT
  tick math, DeDust/Coffee LP invested (priced via TonAPI), Morpho
  APY. Beefy / Seamless / Velodrome still have no daily balance
  row. Realized-yield coverage for those vaults, Polygon, Avalanche,
  TON, and Solana is the History audit, which labels by contract
  address. re.al destination balances stay unverified.
- The DeFi tab is an output of the live snapshot (layout and
  `DeFi!I1` are in "Live snapshot"). It is never an input: invested
  amounts, PnL, and current prices are recomputed from the rows
  just fetched, not copied out of a previous snapshot.
- `defi-portfolio-manager` decides the weekly tickets. The book it
  assesses is this skill's snapshot and history audit.
