# position-sentry

Position Sentry — watches the user's DeFi positions for anomalies: depegs, collateral problems, broken-story news, pool/vault health — and alerts.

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
| Hyperliquid HLP vault | Vault equity only rises when market-making and liquidations are profitable | Equity down >2% in a day (vault took losses) |
| USDC / USDT | Pegged to $1 | Outside $0.98–$1.02 |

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
GET https://api.coingecko.com/api/v3/simple/price?ids=syrupusdc,ethena-staked-usde,lido-staked-ether,ethereum,usd-coin,tether,eusd,lybra-finance-eusd,e-usd&vs_currencies=usd
```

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
  2026-12-04: HLP vault, equity $5,489.28, APR 12.28%.
- Morpho market utilization **>90%** is PRINTED, never alerted
  (threshold reused from DefiAlerts; two markets sit above 0.90
  today — high utilization is normal in a busy lending market, it
  means withdrawals may queue, not that money is lost).
- Never alert on a position's own size: withdrawals are the owner's
  action. Only the share price is protocol-side.

### State and alerting

State: `~/.cache/position-sentry/state.json` — yesterday's prices (the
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

## Live position checks — TON and Solana (scripts/positions.py)

How the non-EVM wallets are checked live. Verified 2026-12-04:
every July snapshot balance matched to the token on TON, and
SOL/JUP/USDC/jlUSDS matched to the token on Solana.

```bash
python3 scripts/positions.py --ton <addr> [--ton ...] --sol <addr> [--sol ...]
```

- **TON — TonAPI v2, keyless, no key:**
  `GET https://tonapi.io/v2/accounts/{address}` → balance in nanoTON
  (1 TON = 1e9). `GET https://tonapi.io/v2/accounts/{address}/jettons`
  → jetton balances with symbol, raw balance, decimals and
  `verification` (whitelist / blacklist / none). Blacklist jettons
  are scam dust (FROZEN GRAM, GRAM Unlock, $BLUM, TSLA) — listed as
  ignored, never valued. TON price: CoinGecko `the-open-network`.
  LP jettons (USDT-SLP, TON-SLP, DeDust LP, Coffee LP) print their
  balance only — their USD value needs a pool quote (Storm / DeDust /
  Coffee), DeBank is the cross-check.
- **Solana — public RPC, keyless, no key:**
  `POST https://api.mainnet-beta.solana.com`
  `{"method": "getBalance", "params": ["<address>"]}` → lamports
  (1 SOL = 1e9).
  `{"method": "getTokenAccountsByOwner", "params": ["<address>",
  {"programId": "TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA"},
  {"encoding": "jsonParsed"}]}` → SPL token accounts: mint +
  uiAmount. SOL price: CoinGecko `solana`. Known mints resolve to
  symbols in the script (JUP, USDC, jlUSDS, wSOL); unknown mints
  print raw so the agent can look them up.
- **What it cannot see:** Save (Solend) deposits are NOT in token
  accounts — the USDC sits in the program, visible only via the
  obligation account. The Sheet's obligation id is truncated
  (97TxAXVm...) — resolve the full address before scripting this.
  fragSOL (July: 39.807133) was not in the Dec 4 token accounts;
  the 0-balance accounts suggest it was sold — confirm via DeBank.
  Jupiter price API returned nothing from this VM on Dec 4, so SPL
  USD values print n/d here; use CoinGecko per-token or DeBank.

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
4. **DeFiLlama hacks feed**: `https://api.llama.fi/hacks` — every
   recorded DeFi hack, matched by whole word against Maple / Fluid /
   Morpho / Ethena / Lido / Lybra (see `scripts/news.py`). Hack-only:
   it never catches defaults, self-lending, depegs or withdrawal
   freezes. No per-hack URL in the feed, items link to
   https://defillama.com/hacks.
5. **browser.search, news vertical** — for anything the RSS feeds
   miss, and for CoinDesk coverage. Exact queries: `Maple Finance
   syrupUSDC default`, `Fluid protocol bad debt`, `Morpho bad debt
   exploit`, `Ethena sUSDe depeg`, `Lido stETH depeg`,
   `Lybra eUSD depeg`. CoinDesk RSS is NOT fetchable by script (429 /
   Vercel checkpoint) — use browser.search for it.
6. **Protocol X accounts via social.search** (official incident posts):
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
  skill — position-sentry is a daily cron by design, and the owner is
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
   $39 instead of $2,362). Why manual: on-chain pool reads need a
   working RPC; public RPCs time out from this VM (tested Dec 4).
2. **Maple withdrawal queue.** Trigger: watch.py prints max
   utilization >0.95 for 3+ days, or news mentions redemption
   delays. Where: Maple app / Dune syrupUSDC queue dashboard. What:
   queue length in hours/days; median was 45h on Oct 31, max 30
   days is not guaranteed.
3. **Aave / Uniswap v3 positions** (if the owner ever holds them).
   Trigger: a new position appears. Where: DeBank profile per
   wallet. Why manual: needs RPC contract reads; no keyless script.
4. **eUSD peg.** Trigger: any Lybra news, or monthly. Where: Lybra
   app; there is no CoinGecko listing and no known Uniswap pool,
   and the eUSD contract address is still unresolved — resolve it
   before any contract-based check. The news scan is the primary
   cover until then.

## Known gaps (do not paper over)

- DeBank misprices receipt tokens (sUSDe at $1.00 vs $1.26 live,
  syrupUSDC at $1.00 vs $1.19 live) — never use DeBank for NAVs.
- eUSD has no CoinGecko listing (the "eusd" id is an unrelated
  microcap — never use it; it once printed $0.00001 and faked a
  depeg). The script does not check eUSD's peg; the news scan covers
  it until a contract-based price source is wired in. Its contract
  address is still unresolved.
- The pool-price cross-check (DefiAlerts' oracle-vs-pool pattern)
  is NOT scripted: public ETH RPCs are unreachable from this VM.
  See Manual checks #1.
- DeFiLlama prices must never be used as an independent market price
  (redemption-rate-derived — see Reused from DefiAlerts).
- Morpho GraphQL retires 2027-01-31 — move the vault check to the
  REST `/state` endpoint before then.
- News judgment is the agent's; the script cannot catch a story that
  breaks without moving a price yet.
- TON / Solana (scripts/positions.py): Save (Solend) deposits are
  invisible to token-account reads — the obligation id in the Sheet
  is truncated (97TxAXVm...), resolve the full address before
  scripting it. fragSOL (July: 39.807133) was not in the Dec 4 token
  accounts — the 0-balance accounts suggest it was sold, DeBank
  cross-check pending. Jupiter price API returned nothing from this
  VM (Dec 4), so SPL USD values print n/d. LP token USD values
  (USDT-SLP, TON-SLP, DeDust LP, Coffee LP) need pool quotes.
