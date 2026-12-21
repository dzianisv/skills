---
name: protocol-exposure-scan
description: Enumerate every protocol and contract a set of wallets has ever touched (EVM, Solana, TON), then research each live position's yield, entry terms and exit terms. Use when asked "what protocols have these wallets used", "where did the yield come from", "can I exit this position and how", "is this vault ERC-4626", or "check a protocol's API for per-wallet history". Research, not a daily alert — it is the slow, thorough pass that crypto-portfolio-sentry does not do. Read-only, never signs, never exits anything without the owner's review.
---

# Protocol Exposure Scan

<role>Researcher mapping a wallet set's full protocol exposure and, for each live position, its yield, how to enter, and how to exit.</role>

<goal>Answer two questions with dated, fetched evidence: (1) which protocols and contracts have these wallets ever interacted with, and what is still live; (2) for each live position, what it pays now, how money gets in, and how money gets out — including whether the exit is currently possible at all.</goal>

This skill was built from a verified multi-chain scan (EVM + Solana + TON) on 2026-12-05. Every method below was run live that day; dated outcomes are examples, not current facts — re-pull everything on each run.

## Scope and rules

- **Enumeration + research only. Read-only. Never signs, never moves funds.** Exit recommendations are advice; the actual exit awaits the owner's review.
- **Wallets come from the run-time config / command line, never from this skill.** No private user numbers (holdings, cost basis, PNL) are written into this public skill.
- **Unknown contracts are listed as unknown, never guessed.** A contract with no verified label gets a row in the unknown table with exactly what is known (first/last seen, flows observed) and nothing more.
- **No P&L math in this skill.** Enumeration + live reads only. Realized P&L reconstruction is separate work.
- **Live or n/d, never from memory.** Every APY, TVL, fee and lockup below is either a live API figure with its source, or n/d with the reason.
- **Routers, zaps, bridges and infra are rows too** (labelled n/a — router/infra), so a later reader can tell "seen, not a position" from "never seen". Approvals count as exposure: an open ERC20 approval to a contract is exposure even with a zero balance.

## Phase 1 — Exposure enumeration

Output table, one row per wallet × protocol × contract:

```
wallet | protocol | chain | contract | first seen | last seen | interaction types | current position
```

`current position` is verified by a **live balance read** (balanceOf / token accounts / TonAPI jettons), never by history alone — history proves the wallet touched it, only a live read proves it still holds it. Drop zero-balance positions; spam/dust tokens (received only, never called) are not protocol exposure; a wallet's own jetton/token accounts are not protocols.

### EVM — chains 1 / 8453 / 42161 / 10 / 137 / 56

1. **Full tx history per wallet × chain:** Ethereum tokentx via Routescan's keyless Etherscan-compatible API (`https://api.routescan.io/v2/network/mainnet/evm/1/etherscan/api`). Blockscout (`eth.blockscout.com`) returns HTTP 403 from this environment — do not call it. A `User-Agent` header is required. Filter by contract client-side.
2. **Approvals:** Blockscout `getLogs` (topic0 = Approval, topic1 = wallet) + `approve()` input decoding from the txlist. If getLogs times out (Optimism did, 60s ×2), decode spenders from every `approve()` tx input instead — spender exposure is still complete; only the event-log cross-check is missing.
3. **Labels:** Blockscout v2 verified contract names/ABIs first; then the Beefy API vault registry (`GET https://api.beefy.finance/vaults`, 3,418 vaults); then the DefiLlama protocols list (`GET https://api.llama.fi/protocols`, 9,185 protocols). Labels from any other source are marked with the source. Unresolved function selectors are recorded by hex (e.g. `0x07ed2379` on 1inch AggregationRouterV6, `0x374f435d` on Morpho Bundler3) — never guessed from the selector alone.
4. **Where tx history is blocked** (see Coverage gaps), fall back to the ERC-4626 + `balanceOf` live read over the known contract set — that proves current positions but not history. Say so in the report.

### Solana

- **History:** `getSignaturesForAddress` with complete pagination (limit 1000, `before` cursor), then `getTransaction` (jsonParsed, maxSupportedTransactionVersion 0) for **every** signature. Use `https://api.mainnet-beta.solana.com` only — `solana.publicnode.com` returns `[]`/`null` for history calls on this VM. JSON-RPC **batch** `getTransaction` is truncated by the egress proxy — fetch sequentially, one call at a time (~1 tx/s).
- **Programs:** collect every invoked program ID from top-level + inner instructions; label from the Carbon decoder catalog, the Jupiter program-id-to-label API, Bitquery, Moralis, Fragmetric docs and the Substreams SVM registry. Swap-route legs (Jupiter aggregator routes touch a dozen AMMs per swap) are "swap only", not positions — a program is a position only if the wallet holds its receipt token or has an open obligation.
- **Balances:** `getTokenAccountsByOwner` on **both** token programs — SPL `TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA` AND Token-2022 `TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb`. Querying only SPL once hid a Token-2022 LST account and faked a "sold" claim.
- **Lending (Solend / Save):** obligations via `getProgramAccounts` on `So1endDq2YkqhipRh3WViPa8hdiSpxWy6z3Z6tMCpAo` with memcmp offset 42 = wallet. An obligation holds up to 10 deposit entries, stride 88 bytes from the first reserve at offset 204 (amount = u64 LE at reserve+32). **Live shares NEVER come from `depositedAmount`** — that field is provably stale (Dec 5, 2026: one phantom duplicate USDC entry, three stale entries for positions fully withdrawn Sep 10–14, 2025). Live shares are reconciled from the obligation's tx history per reserve (cToken minted − burned, attributed via the Solend deposit/withdraw instructions). Any mismatch prints as a warning; unverifiable history prints an unpriced row, never a `depositedAmount` fallback.
- **Flows:** figures are observed wallet token deltas in txs containing that program — one tx usually contains several programs, so the same flow is attributed to each. **Do not add flows across rows.**

### TON

- **History:** TonAPI v2, keyless — `GET https://tonapi.io/v2/accounts/{address}/events` with `before_lt` pagination, plus `/accounts/{address}`, `/jettons`, `/nfts` for live balances. **Completeness check:** re-query with `before_lt` = oldest lt; 0 older events means the history is complete back to deployment. (Dec 5: 82 events, 2025-02-03 → 2026-11-16, complete.)
- **Labels only from:** TonAPI `interfaces` (e.g. `storm_vault`, `evaa_master`, `affluent_pool`, `dedust_pool`, `stonfi_router`), TonAPI jetton-master metadata (name/description), TonAPI-decoded op names (`StormVaultStake`, `DedustDepositLiquidity`, `CoffeeDepositLiquidity`), and on-chain transfer comments (`EVAA supply.`, `EVAA withdraw.`). Anything without such a label is unknown.
- **Quirks:** TonAPI event actions **omit some jetton mints** (Storm SLP mints, Coffee LP mint have no `JettonMint` action) — those positions are evidenced by the deposit event + the live balance instead. Expect HTTP 429s during per-address identification; retry, do not skip. TonAPI calls native TON "Gram" in some LP names — verify the pool legs before trusting the name.

## Phase 2 — Per-protocol yield / entry / exit research

For each live position, one row:

```
protocol | chain | live APY | TVL | entry terms | exit terms | ERC-4626 | verdict
```

- **Live APY:** DefiLlama yields API (`GET https://yields.llama.fi/pools`, largest-TVL pool per project+symbol — note the pool id and the fetch time) or the protocol's own API. Live or n/d with the reason — never from memory, never a stale rate. Note the 30-day APY change where the API gives it; a halved yield is itself a finding.

**Live net APY rule (vault yields).** Never quote a DeFiLlama pool APY (`yields.llama.fi`, `defillama.com/yields/pool/...`) alone as a vault's actual yield. DeFiLlama can report a gross, lagged, or market-level rate and does not show curator/performance fees. Before citing or recommending any vault or lending pool, pull the live **net APY after curator/performance fees** from the protocol's own API or app, matched by chain + contract address (not by symbol — several vaults can share one symbol):

- Morpho vaults: `POST https://api.morpho.org/graphql` → v1 `vaults { state { apy netApy fee } }`, v2 `vaultV2s { apy netApy performanceFee }`. `apy` is gross; `netApy` is after the curator/performance fee. Quote `netApy` and the fee. (GraphQL is deprecated, removal 2027-01-31; REST `/v0/vaults-v1|vaults-v2/{chainId}:{address}` gives the fee (`fee_wad` / `performance_fee_wad`), and REST `apy-averages` is a trailing average that is not the spot net rate — never present it as live net APY.)
- Fluid, Aave, Kamino, Maple, Euler, Beefy and others: the protocol's own app/API net supply rate after any vault/performance fee (e.g. Beefy `/apy/breakdown` shows `beefyPerformanceFee`).
- DeFiLlama is fine for discovery, 30-day history, and TVL context — never as the quoted vault yield.

In every yield comparison, show **curator/performance fee** and **live net APY** side by side, with source and fetch time. If DeFiLlama's figure differs from the protocol's net rate, flag the gap and use the protocol's net rate. If the protocol net rate cannot be fetched, print `[UNAVAILABLE]` / `[VERIFY LIVE]` — do not fall back to DeFiLlama.
- **Entry terms:** how money gets in (app, contract call), minimum deposit if published (n/d if not), deposit fee if any.
- **Exit terms:** the part that matters — queue (median wait, max, is the max guaranteed?), lockup (from most recent deposit? does a top-up restart the clock?), dynamic withdrawal limits or fees, instant-swap alternative and its cost. Verify the exit path is **currently open**, not just documented: read `maxWithdraw`/`maxDeposit` on-chain for 4626 vaults (see below).
- **Verdict:** one word — KEEP / EXIT / WATCH — plus one line of reason. Verdicts are advice; exits await the owner's review.

### Reference outcomes (verified Dec 5, 2026 — examples, re-pull on every run)

| Protocol | Chain | Live APY (Dec 5) | Exit terms (Dec 5) | Verdict (Dec 5) |
|---|---|---|---|---|
| Maple syrupUSDC | ETH | 5.31% (pool `43641cf5-…`, 30d +0.21%), TVL $601.7M | FIFO queue, median ~45h (Oct 31), max 30d not guaranteed; instant alt: swap on Uniswap/Balancer | KEEP |
| Fluid fUSDT | ETH | 2.44% (pool `4e8cc592-…`, TVL $109.4M, 30d −2.04%) — **halved from ~4.84%** | Instant atomic redeem, no fee; subject to liquidity + adaptive limits; 10% of interest kept by protocol | EXIT |
| Morpho exmUSDC vault | Base | 0% (Morpho GraphQL apy/netApy 0) | **BLOCKED: `withdrawable_assets` = 0 — not withdrawable by any path**; share price 1.064761 | EXIT — URGENT |
| Ethena sUSDe | ETH | 5.23% (pool `66985a81-…`), TVL $992.6M | **Cooldown cut to ZERO on 2026-11-26** (`cooldownDuration` 86,400s → 0) — instant ERC-4626 redeem now, can be reinstated | EXIT (synthetic, close-listed; exit is instant now) |
| Solend cUSDC | Solana | n/d — DefiLlama lists zero Solend pools; Solend API `/v1/reserves` needs reserve ids (empty for main market); `/v1/stats` confirms $174.9M deposits, no per-asset rate | Withdraw anytime subject to pool liquidity; no queue documented | WATCH |
| Veranta jUSDC | Base | 14.55% (pool `ae3397ed-…`, 30d −12.05%), TVL $9.24M | Synchronous ERC-4626 redeem, no queue, but **dynamic withdrawal fee 0.5–1.5%**; utilisation limits can block exits; risk rated **Severe** | EXIT |
| Hyperliquid HLP | Hyperliquid L1 | 8.54% APY (pool `c676790b-…`), TVL $149.6M | **4-day lockup from most recent deposit** (any top-up restarts the clock on the whole balance); then withdraw to spot at NAV | EXIT — plan around the lock, do not top up |
| Storm USDT-SLP | TON | 2.20% (pool `94623cbe-…`), TVL $2.38M — **collapsed vs 12–18% advertised** | Redeem SLP → USDT in app; no lockup; payout = SLP price, falls when traders profit (LPs are counterparty) | EXIT |
| DeDust TON/USDT LP | TON | n/d — no DefiLlama pool; DeDust API v2 pool returns 24h fees = 0 / volume = 0 | Burn LP anytime; IL applies | EXIT — thin pool, zero fees in last 24h |
| Coffee TON/USDT LP | TON | n/d — `api.swap.coffee/v1/pools` HTTP 502 | Burn LP anytime, no lockup documented | EXIT — rate unverifiable, API down |
| Jupiter Lend Earn jlUSDS | Solana | 5.90% (pool `0d01dc1f-…`), TVL $1.60M | Redeem jlUSDS → USDS; **dynamic withdrawal limits** (up to 50% of supply per 6h) — not instant in a rush; lenders get 90% of interest | EXIT |
| Fragmetric fragSOL | Solana | n/d primary — no DefiLlama coverage; proxy: Exponent PT-fragSOL 3.14% APY | Unstake queue **~3 epochs + 0.2% exit fee**; fast alt: sell wfragSOL in trading pool | WATCH |
| Beefy (OP vaults) | Optimism | n/d — named moo vaults EOL/retired; none in DefiLlama's live Beefy OP pools | — | CLOSED (all 2023–2024 positions verified 0) |

## Phase 3 — Protocol APIs (Morpho & Beefy, live-tested Dec 5, 2026)

### Morpho — per-wallet history: YES (REST v0)

Base `https://api.morpho.org`, keyless for reads. OpenAPI: `https://docs.morpho.org/openapi.json` (76 paths). Vault selector is `{chainId}:{address}`, e.g. `8453:0x23479229e52Ab6aaD312D0B03DF9F33B46753B5e`.

| Endpoint | Result |
|---|---|
| `GET /v0/vaults-v1/{vault}/users/{user}/position/activity` | **Full timestamped deposit/withdraw event log with tx hashes** — the history source. Verified: exactly 1 event for a $10,000 deposit (2025-10-24, via router, tx hash recorded); an exited position returns deposit + full withdraw. |
| `GET /v0/vaults-v1/{vault}/users/{user}/position/history` | Daily balance snapshots, last ~30 days only. Balances over time, not events — no amounts, no tx hashes. |
| `GET /v0/vaults-v1/{vault}/state` | `total_assets`, `total_supply`, `withdrawable_assets`, `share_price_ray` — the exit-liquidity read. |
| `GET /v0/vaults-v1/{vault}/users/{user}/position` | `shares`, `assets`, `max_withdraw_assets`, `max_withdraw_limited_by` (e.g. `vault_liquidity`). |
| `GET /v0/vaults-v1/{vault}/users/{user}/position/performance` | `net_earnings_assets`, `return_on_capital` (average-cost accounting). |
| `GET /v0/vaults-v1/{vault}/allocations`, `.../apy-averages?lookback=seven_days` | Per-market supply; APY averages. |
| `GET /v0/vaults-v1`, `/v0/vaults-v2`, `/v0/chains` | Vault lists (cursor pagination); chains + last indexed block. |
| `GET /v0/vaults-v1/{vault}/users`, `.../history`, `/v0/vaults`, `/v0/users/<addr>`, `/v0/transactions`, `/v0/positions`, `/v0/markets` | **404 — do not exist.** Nest `…/users/<user>/position/history` and `…/position/activity` instead. |

Equivalent routes exist for V2 (`/v0/vaults-v2/…/position/history`, `…/position/activity`) and Blue markets (`/v0/blue/markets/…/users/…/position/history`), plus `/v0/midnight/users/{user}/transactions` — listed in the OpenAPI spec, **not live-tested** (no such positions on the test wallets).

**Do not use GraphQL** (`POST https://api.morpho.org/graphql`): deprecated, retires 2027-01-31, and the v1 lookup misses Vault V2. Current positions: `GET /v0/vaults-v1/users/{user}/positions` and `GET /v0/vaults-v2/users/{user}/positions`. V2 vault state is `GET /v1/vaults-v2/{chain}:{address}/state` (the `/v0` v2 state route 404s).

**Enter/exit via API — PARTLY, key-gated, builds calls only, never executes.** Action API `POST /v0/actions/vaults-v1/{vault}/deposit|withdraw` (and V2 equivalents), base `https://private.api.morpho.org`, key in `x-api-key`. Keyless = HTTP 403 `api_key_required` on both hosts (verified). With a key it returns the transaction calls for the wallet to sign — it never moves funds. Direct on-chain ERC-4626 `deposit`/`withdraw`/`redeem` needs no key at all.

### Beefy — per-wallet history: NO

Base `https://api.beefy.finance`, keyless, no auth on data endpoints. Global vault/APY/TVL/price data only:

| Endpoint | Result |
|---|---|
| `GET /vaults` (3,418 vaults), `GET /vaults/<chain>` | Vault registry: `id`, `name`, `token`, `tokenAddress`, `earnContractAddress`, `status`, `platformId`, `assets`, `risks`, `createdAt`. Lookup is by **string id, not address** (`/vaults/<address>` → 404 `chainId not found`). |
| `GET /apy`, `GET /apy/breakdown` | Per-vault APY map / breakdown (`compoundingsPerYear`, `beefyPerformanceFee`, `totalApy`, `vaultApr`). |
| `GET /tvl`, `GET /prices`, `GET /lps`, `GET /fees` | Per-vault TVL; token/USD prices; LP prices; per-vault fees. |

**No per-wallet endpoint exists at all** — `/user`, `/address/<addr>`, `/balances/<addr>`, `/history/<addr>`, `/harvests` all 404 (verified Dec 5). Per-wallet history must come from on-chain event logs (the vault mooToken's ERC-20 `Transfer` events, plus `Deposit`/`Withdraw` events) or a third-party indexer. **Enter/exit via API: NO.** Deposit/withdraw are direct on-chain calls to `earnContractAddress`: `approve(want, amount)` then `deposit(uint256)` / `withdraw(uint256)` / `depositAll()` / `withdrawAll()`.

## ERC-4626 as the uniform vault read

**Detection (keyless, stdlib `eth_call` via publicnode RPCs):** `asset()` + `totalAssets()` + `convertToShares(1e18)` + `convertToAssets(1e18)` all returning = vault. A clean revert on `asset()` with a working `symbol()`/`decimals()` = real token, not a 4626 vault (Base syrupUSDC/sUSDe are bridged tokens, NOT 4626 on Base). Selectors, computed with keccak-256 (not from memory): `asset() 0x38d52e0f`, `totalAssets() 0x01e1d114`, `convertToShares(uint256) 0xc6e6f592`, `convertToAssets(uint256) 0x07a2d13a`, `deposit(uint256,address) 0x6e553f65`, `withdraw(uint256,address,address) 0xb460af94`, `redeem(uint256,address,address) 0xba087652`, `maxDeposit(address) 0x402d267d`, `maxWithdraw(address) 0xce96cb77`, `maxRedeem(address) 0xd905777e`, `balanceOf(address) 0x70a08231`.

**Live position read:** `balanceOf(wallet)` → `convertToAssets(shares)`. Verified exact against tokentx nets for every receipt token and against protocol APIs (Morpho: `totalAssets()`, shares and `balanceOf` agree with REST/GraphQL to the wei).

**ALWAYS read `maxDeposit`/`maxWithdraw` FIRST.** The Morpho exmUSDC vault (Dec 5, 2026) proves both can be 0 while the interface is fully present: `maxDeposit = maxMint = maxWithdraw = maxRedeem = 0` for the wallet, vault `withdrawable_assets: 0`, REST `max_withdraw_assets: 0`, `max_withdraw_limited_by: "vault_liquidity"`. The vault holds no liquid USDC, so a withdraw would fail even though the interface exists. Treat 0 as "cannot enter/exit now", not as an error — and never assume a 4626 `deposit()` will succeed just because the function exists.

**Batching:** batch `eth_call` on `base.publicnode.com` rate-limits (−32005) — use single calls with ~0.6s gaps there; ETH/OP tolerate batches of 100.

**Uniformity verdict (verified on-chain Dec 5, 2026):**

| Protocol | ERC-4626? |
|---|---|
| Morpho V1 vaults | YES — conversions agree with the API to the wei |
| Maple (ETH), Fluid, Ethena (ETH), Veranta | YES |
| Beefy vaults | **NO** — `asset()` / `totalAssets()` / `convertToAssets()` all revert; own ABI: `want()` / `getPricePerFullShare()` / `deposit(uint256)` / `withdraw(uint256)` / `depositAll()` / `withdrawAll()` |
| Solana jlToken (Jupiter Lend Earn) | ERC-4626-semantics per Jupiter docs (Solana has no ERC-4626) |
| stETH | No — and a known reconciliation exception: `balanceOf` > tokentx net because of rebasing. Do not flag as a mismatch. |

A single generic 4626 script covers Morpho, Maple (ETH), Fluid, Ethena and Veranta — **not** Beefy. Each protocol family needs its own adapter.

## Coverage gaps — where the scan stops (exact, do not hide)

1. **Base / Arbitrum / Polygon tx history:** Blockscout is HTTP 403; Routescan tokentx is Ethereum-only; Etherscan V2 without a key refuses those chains. Base positions can still be verified by the ERC-4626 + `balanceOf` live read and Morpho REST activity. **Arbitrum / Polygon / BSC history stays unverified without a working explorer.**
2. **Hyperliquid HLP not verifiable from EVM** — lives on Hyperliquid L1; the Arbitrum bridge path is blocked. HLP figures in the Dec 5 scan come from prior context (Hyperliquid API), not from the scan.
3. **Solend APY n/d** — DefiLlama lists zero Solend pools; Solend API `/v1/reserves` needs reserve ids (empty for main market); `/v1/stats` confirms deposits but no per-asset rate.
4. **Coffee TON/USDT APY n/d** — `api.swap.coffee/v1/pools` HTTP 502.
5. **DeDust TON/USDT APY n/d** — pool found, but 24h fees/volume = 0 in the API.
6. **Fragmetric APY n/d from primary APIs** — no DefiLlama coverage; only a third-party monitor's PT-fragSOL 3.14% proxy.
7. **Morpho Action API success path untested** — no API key available; keyless behaviour (403 on both hosts) is proven, the success path is documented-only. Morpho V2/Blue/Midnight history routes listed in the spec, not live-tested.
8. **Solana:** `solana.publicnode.com` returns `[]`/`null` for history calls on this VM — unusable; `api.mainnet-beta.solana.com` only. JSON-RPC batch `getTransaction` truncated by the egress proxy — fetches are sequential single calls.
9. **TON:** three HTTP 429s during identification, all retried successfully; no range left unverified. TonAPI event actions omit some jetton mints (Storm SLP, Coffee LP) — positions evidenced by deposit event + live balance. Which EVAA master is main vs LP pool is unverified.
10. **Maple min deposit n/d** — not published on the yield listing.

## Relationship to crypto-portfolio-sentry

This skill is the **research** half; `crypto-portfolio-sentry` is the **daily alert** half and stays fast. The sentry watches prices, NAVs, share prices and news every day; this skill runs on demand (new wallet, new position, a sentry warning, or a periodic deep-dive) and answers what the sentry cannot: full history, who the counterparties are, whether the exit is open, and what the yield actually is now. Findings from a scan that change a position's story (e.g. a vault's `maxWithdraw` hitting 0, a yield halving) are fed back to the sentry's watchlist and risk column — the sentry does not re-derive them.

## Sources (all keyless, verified 2026-12-05)

- Ethereum tokentx: Routescan `https://api.routescan.io/v2/network/mainnet/evm/1/etherscan/api` (Blockscout is HTTP 403).
- Blockscout v2 addresses + smart-contracts (verified names/ABIs); selector decoding from on-chain ABIs + keccak.
- Beefy API `https://api.beefy.finance/vaults` (3,418 vaults); DefiLlama `https://api.llama.fi/protocols` (9,185 protocols); DefiLlama yields `https://yields.llama.fi/pools`.
- publicnode RPCs (ethereum, optimism, base) for all ERC-4626 + balanceOf reads.
- Solana RPC `https://api.mainnet-beta.solana.com`; labels from Carbon decoder catalog, Jupiter program-id-to-label API, Bitquery, Moralis, Fragmetric docs, Substreams SVM registry.
- TonAPI v2 (no key): events with `before_lt` pagination, completeness verified by re-query.
- Morpho REST `https://api.morpho.org` (v1 and v2 vaults; OpenAPI `https://docs.morpho.org/openapi.json`). GraphQL is deprecated and is not used.
- Solend API `https://api.solend.fi/v1/stats`; DeDust API `https://api.dedust.io/v2/pools`; AlphaGrowth TON yields; Ethena cooldown-zero (2026-11-26); HLP lockup (Hyperliquid docs); Jupiter Lend Earn (docs.jup.ag).
