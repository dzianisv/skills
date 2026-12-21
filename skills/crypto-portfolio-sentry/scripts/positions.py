#!/usr/bin/env python3
"""Position Sentry — unified position lister (common listing logic).

One lister for every wallet, every chain: positions, pools, what is
inside each, how much yield it gives, and what risks each carries.
Default output is ONE table for ALL wallets:

    Wallet | Asset | Protocol/app | APY | Total invested | Current Value
    | Date deposited | Possible risks

Total invested — ONE uniform rule, no per-protocol forensics: the sum
of the underlying tokens the wallet actually sent INTO the protocol,
read from transaction history (Routescan tokentx / Solana signatures
/ TonAPI). Wallet stables are cash: invested = current balance.
n/d is a LAST resort, only when the deposit txs genuinely cannot be
found keyless, with a one-line reason. USD at deposit-date price only
where cheap (DefiLlama historical, keyless); otherwise token units
plus the deposit date. Approximations are labelled plainly ("≈").

Addresses come from the command line only — never hardcoded, never
committed with balances:

    python3 positions.py --evm 0x... --evm 0x... --ton UQ... --sol ...
        [--label 0x...:L1] [--deposit-cache PATH] [--refresh-deposits]

How each chain is listed (all keyless, stdlib only):

EVM — two layers. (1) eth_call balanceOf over a registry of verified
contracts (publicnode RPCs: ethereum/base/optimism/arbitrum — the
Arbitrum registry was added Dec 7, 2026 after a sixth EVM wallet
holding cbBTC on Arbitrum was found invisible to the lister; its
address/label come from the cron/CLI, never hardcoded here).
(2) Registry covers the majors. Rabby token_list returns [] and
keyless Zerion returns 402 — neither is called. On top:
Morpho vault positions (REST v1 + v2), Hyperliquid
spot / perps / vaults (info API), Merkl claimable rewards.
Invested: ONE tokentx scan per wallet via Routescan's keyless
Etherscan-compatible API (Ethereum). Blockscout returns HTTP 403
from this environment and is not called. Maple = net USDC to the
SyrupRouter; Fluid = net USDT to the FluidLiquidityProxy; sUSDe =
net USDe to the StakedUSDe contract; stETH = net mints from 0x0.
Base/Arbitrum/Optimism tokentx is not on Routescan; Morpho invested
uses Morpho REST position/activity.
TON — TonAPI account + jettons; Storm vaults API for SLP rates/APR.
Invested: USDT-SLP = net USDT flow to/from the Storm USDT vault
(USDT jetton history, deduped by event_id). TON-SLP history is
incomplete (3 transfers netting to 0 — mints not visible) — n/d.
Solana — getTokenAccountsByOwner on BOTH token programs (SPL
TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA AND Token-2022
TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb — querying only SPL
once hid fragSOL and faked a "sold" claim); Solend obligations via
getProgramAccounts (memcmp offset 42 = wallet). An obligation holds
up to 10 deposit entries, stride 88 bytes from the first reserve at
offset 204 (amount = u64 LE at reserve+32). Reading only entry 0
misses later deposits. Each
entry's reserve is identified by its liquidity mint (bytes 42..74
of the reserve account): USDC
EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v, SOL
So11111111111111111111111111111111111111112, USDS
USDSwr9ApdHk5bvJKMjzff41FfuX8bSxdKcR81vTwcA. Entries price at the
LIVE cToken exchange rate from the Solend API
(api.solend.fi/v1/reserves, cTokenExchangeRate per reserve pubkey —
verified Dec 6, 2026: main-market USDC 1.319353, SOL 1.197442,
USDS 1.152481). Rate unreadable or implausible -> row UNPRICED,
never a stale July rate or a par 1.0 floor (the Dec 6 audit class:
receipt tokens priced at par/proxy fake yield signs).
LIVE SHARES RULE (Dec 5 fix): the obligation's depositedAmount
field is UNTRUSTED — never use it as the live balance. Live
shares come from the obligation's own tx history (cToken minted
minus cToken burned per reserve, attributed via the Solend
deposit/withdraw instructions). The field has been observed stale
in both directions (phantom duplicate entries and leftover entries
after a full withdraw). Any mismatch between depositedAmount and
tx history prints as a
warning; if the tx history cannot be fetched, the row is unpriced
and the note says exactly what is unverified — never silently
fall back to depositedAmount.
Invested: net underlying flow from the obligation's (or token
account's) txs — getSignaturesForAddress + getTransaction, per-mint
balance deltas for wallet-owned accounts.

Cleanup rules (from defi-accountant): drop zero-balance positions;
SOL token balance > 0, native SOL > 0.001, TON jettons > 0.001,
Solend shares == 0 skipped, spam/blacklist tokens ignored.

Yield column: current APR only where a protocol exposes it keyless
(HLP from vaultDetails; Maple/sUSDe/Fluid/stETH/Save from DefiLlama
yields; Storm SLP from the Storm vaults API). Never invent a rate:
unknown prints n/d with the source. Morpho vault APY is n/d
(GraphQL netApy returns 0, REST has no APY field).

Risk column: REAL risks only, no noise. Live checks recomputed from
the watch.py state baselines (peg outside $0.98–$1.02, NAV down >2%
vs yesterday, stETH/ETH < 0.98, Morpho share price down >1%, HLP
equity down >2%, perp liquidation price) plus the two documented
structural flags (Maple self-lending, eUSD 50% Morpho exposure).
Everything else prints "—". News-driven risks surface via the daily
news scan, not this table.

NOTE on eUSD: Reserve Protocol "Electronic Dollar" (Base
0xCfA3Ef56d303AE4fAabA0592388F19d7C3399FB4) is a basket of
yield-bearing USDC/USDT derivatives. Lybra eUSD is a different
token — never confuse them. Watch: the basket carries Morpho
exposure (Gauntlet vaults).

Known gaps (see SKILL.md "Unified listing" for the full list):
AsterDEX (in-app only, account privacy), Lighter (API returns
empty), jUSDC contract unresolved (DeBank only), Uniswap V3 NFT
positions (needs NPM reads), Polygon POL staking, DeDust /
Coffee LP price (TonAPI only, pool lookup ambiguous), fragSOL
exit-queue fee (not deducted from the redemption-rate value),
DeBank is EVM-only (never for SOL/TON), Solana prices use Jupiter
Price v3 (v2 is 404), 1inch API is key-gated (Ethereum trade
history: Routescan tokentx).

Receipt/LST/vault pricing (Dec 6, 2026 audit hardening): every
receipt token prices at a LIVE redemption/NAV/exchange rate or is
UNPRICED with the reason — never silent par, never a stale static
price. ERC-4626 vaults (Ethereum syrupUSDC/sUSDe/fUSDT) price at
on-chain convertToAssets NAV x underlying price; fragSOL at the
Fragmetric fund-account rate; Solend cTokens at the Solend API
cTokenExchangeRate; Storm SLP at the Storm API redemption rate
(preferred over TonAPI's jetton price); HLP/Morpho at protocol
equity/assets. Market-priced receipts (stETH, cbETH, bridged
Base syrupUSDC/sUSDe, jlUSDS) carry their source + fetch date in
NOTES; any externally-sourced figure older than 7 days is labelled
STALE. finalize() runs mechanical validation (split sums,
negative staking/lending yield red flags, duplicate raw+receipt
exposure) into NOTES — see SKILL.md "Accounting rules".
"""

import argparse
import base64
import json
import os
import sys
import time
import urllib.request
from datetime import datetime, timezone

UA = {"User-Agent": "crypto-portfolio-sentry/1.0"}
ZERO = "0x0000000000000000000000000000000000000000"

# --- verified contracts (Dec 4, 2026; see SKILL.md for provenance) ---
# (symbol, address, decimals, coingecko id or None)
EVM_RPC = {
    "ethereum": "https://ethereum.publicnode.com",
    "base": "https://base.publicnode.com",
    "optimism": "https://optimism.publicnode.com",
    # Arbitrum added Dec 7, 2026: a sixth EVM wallet holds cbBTC
    # there and was invisible (Morpho/Merkl already scanned 42161,
    # the balance registry did not). Native asset is ETH, so the
    # native-balance pricing below stays correct. Polygon is NOT
    # added: its native asset is POL, not ETH, and the native row
    # would misprice — Polygon stays manual (see GAPS).
    "arbitrum": "https://arbitrum-one.publicnode.com",
}
EVM_TOKENS = {
    "ethereum": [
        ("USDC", "0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48", 6, "usd-coin"),
        ("USDT", "0xdAC17F958D2ee523a2206206994597C13D831ec7", 6, "tether"),
        ("WETH", "0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2", 18, "ethereum"),
        ("stETH", "0xae7ab96520DE3A18E5e111B5EaAb095312D7fE84", 18, "lido-staked-ether"),
        ("sUSDe", "0x9d39A5DE30e57443BfF2A8307A4256c8797A3497", 18, "ethena-staked-usde"),
        ("syrupUSDC", "0x80ac24aa929eaf5013f6436cda2a7ba190f5cc0b", 6, "syrupusdc"),
        ("fUSDT", "0x5c20b550819128074fd538edf79791733ccedd18", 6, None),
        ("MORPHO", "0x58d97b57bb95320f9a05dc918aef65434969c2b2", 18, "morpho"),
        ("cbETH", "0xbe9895146f7af43049ca1c1ae358b0541ea49704", 18, "coinbase-wrapped-staked-eth"),
        ("LINEA", "0x1789e0043623282d5dcc7f213d703c6d8bafbb04", 18, "linea"),
        ("STRK", "0xca14007eff0db1f8135f4c25b34de49ab0d42766", 18, "starknet"),
        ("PAXG", "0x45804880de22913dafe09f4980848ece6ecbaf78", 18, "pax-gold"),
        ("POL", "0x455e53cbb86018ac2b8092fdcd39d8444affc3f6", 18, "matic-network"),
    ],
    "base": [
        ("USDC", "0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913", 6, "usd-coin"),
        ("eUSD", "0xCfA3Ef56d303AE4fAabA0592388F19d7C3399FB4", 18, "electronic-usd"),
        ("cbBTC", "0xCbB7C0000aB88B473b1f5aFd9ef808440eed33bf", 8, "coinbase-wrapped-btc"),
        ("sUSDe", "0x211cc4dd073734da055fbf44a2b4667d5e5fe5d2", 18, "ethena-staked-usde"),
        ("syrupUSDC", "0x660975730059246a68521a3e2fbd4740173100f5", 6, "syrupusdc"),
        ("MORPHO", "0xbaa5cc21fd487b8fcc2f632f3f4e8d37262a0842", 18, "morpho"),
        ("cbETH", "0x2ae3f1ec7f1f5012cfeab0185bfc7aa3cf0dec22", 18, "coinbase-wrapped-staked-eth"),
    ],
    "optimism": [
        ("OP", "0x4200000000000000000000000000000000000042", 18, "optimism"),
    ],
    # Arbitrum contracts verified live Dec 7, 2026 via publicnode
    # eth_call (symbol/decimals/balanceOf): cbBTC is the same
    # CREATE2 address as on Base, 8 decimals.
    "arbitrum": [
        ("cbBTC", "0xCbB7C0000aB88B473b1f5aFd9ef808440eed33bf", 8, "coinbase-wrapped-btc"),
        ("USDC", "0xaf88d065e77c8cC2239327C5EDb3A432268e5831", 6, "usd-coin"),
        ("USDT", "0xFd086bC7CD5C481DCC9C85ebE478A1C0b69FCbb9", 6, "tether"),
        ("WETH", "0x82aF49447D8a07e3bd95BD0d56f35241523fBab1", 18, "ethereum"),
        ("WBTC", "0x2f2a2543B76A4166549F7aaB2e75Bef0aefC5B0f", 8, "wrapped-bitcoin"),
        ("ARB", "0x912CE59144191C1204E64559FE8253a0e49E6548", 18, "arbitrum"),
    ],
}
# NO static price fallbacks (Dec 6, 2026 audit): an undated static
# price (the old eUSD $0.9984 "Merkl" fallback) is a stale figure
# shipped without a date — the DeDust "zero fees" class. A token
# with no live price is UNPRICED with a note, never par/static.
# ERC-4626 vaults verified on-chain Dec 5, 2026 (see protocol-exposure-scan
# skill): the token contract IS the vault. Base syrupUSDC/sUSDe are bridged
# tokens, NOT 4626 on Base — never call maxWithdraw/convertToAssets on them.
EVM_4626_VAULTS = {
    "ethereum": {"sUSDe", "syrupUSDC", "fUSDT"},
}
# Underlying price source per 4626 vault: (coingecko id, llama contract).
# NAV (convertToAssets) is in underlying units; USD = NAV x underlying.
EVM_4626_UNDERLYING = {
    "syrupUSDC": ("usd-coin", None),
    "fUSDT": ("tether", None),
    "sUSDe": (None, "0x4c9EDD5852cd905f086C759E8383e09bff1E68b3"),  # USDe
}

# Protocol/app label per EVM receipt token — the table's Protocol/app
# column names the protocol, not the wallet that holds the token.
EVM_PROTOCOL = {
    "syrupUSDC": ("Maple", "syrupUSDC"),
    "sUSDe": ("Ethena", "sUSDe"),
    "fUSDT": ("Fluid", "fUSDT lending"),
    "stETH": ("Lido", "stETH"),
    "cbETH": ("Coinbase", "cbETH"),
    "eUSD": ("Reserve", "eUSD"),
    "MORPHO": ("Morpho", "token"),
    "cbBTC": ("Coinbase", "cbBTC"),
    "WBTC": ("BitGo", "WBTC"),
}
# native chain symbols for eth_getBalance pricing
NATIVE_CG = {"ethereum": "ethereum", "base": "ethereum", "optimism": "ethereum",
             "arbitrum": "ethereum"}

# --- deposit / invested derivation (see "Total invested" above) ---
SYRUP_ROUTER = "0x134ccaaa4f1e4552ec8aecb9e4a2360ddcf8df76"  # Maple SyrupRouter (verified Dec 4)
FLUID_PROXY = "0x52aa899454998be5b000ad077a46bbe360f4e497"   # FluidLiquidityProxy
USDC_CONTRACT = "0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48"
USDT_CONTRACT = "0xdAC17F958D2ee523a2206206994597C13D831ec7"
USDE_CONTRACT = "0x4c9EDD5852cd905f086C759E8383e09bff1E68b3"  # Ethena USDe (40 hex chars — the earlier 38-char constant silently matched nothing)
SUSDE_CONTRACT = "0x9d39A5DE30e57443BfF2A8307A4256c8797A3497"
STETH_CONTRACT = "0xae7ab96520DE3A18E5e111B5EaAb095312D7fE84"
WETH_CONTRACT = "0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2"
# Blockscout eth.blockscout.com returns 403. Ethereum tokentx uses
# Routescan's keyless Etherscan-compatible API.
ROUTESCAN_ETH = (
    "https://api.routescan.io/v2/network/mainnet/evm/1/etherscan/api"
)
TON_USDT_MASTER = "0:b113a994b5024a16719f69139328eb759596c38a25f59028b146fecdc3621dfe"  # Tether USDT jetton master
USDS_MINT_SOL = "USDSwr9ApdHk5bvJKMjzff41FfuX8bSxdKcR81vTwcA"

MORPHO_API = "https://api.morpho.org"
MORPHO_CHAINS = [1, 8453, 42161, 10, 137]
HYPERLIQUID_INFO = "https://api.hyperliquid.xyz/info"
MERKL_CHAINS = [1, 8453, 42161, 10, 137]
# Merkl compensation -> position link (Dec 5, 2026): a payout whose
# breakdown `reason` is a known compensation campaign is shown on the
# row of the position it compensates, so the loss and its compensation
# stay visible together in the daily table. Only reasons with an
# identifiable position are linked — anything else stays in the
# generic claimed NOTES line.
# reason -> (vault address, incident label, display name)
MERKL_COMPENSATION_LINKS = {
    "resolv-compensation": (
        "0x23479229e52ab6aad312d0b03df9f33b46753b5e",
        "Resolv loss (open)", "Resolv"),
}
# Rabby token_list returns [] from this environment — not called.
# Keyless Zerion returns HTTP 402 — not called.
JUPITER_PRICE_V3 = "https://lite-api.jup.ag/price/v3?ids={}"
SAVE_API = "https://api.save.finance/v1/reserves?scope=all&deployment=production"
KAMINO_MARKETS = "https://api.kamino.finance/kamino-market"
KAMINO_METRICS = (
    "https://api.kamino.finance/kamino-market/{market}/reserves/metrics"
    "?env=mainnet-beta"
)

TONAPI = "https://tonapi.io/v2"
STORM_VAULTS = "https://api5.storm.tg/api/vaults"

SOL_RPC = "https://api.mainnet-beta.solana.com"
SOL_RPC_BALANCE = "https://solana.publicnode.com"  # mainnet-beta getBalance 429s from this VM (Dec 4); publicnode getBalance works, but blocks getTokenAccountsByOwner — route by method
SOL_PROGRAM_SPL = "TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA"
SOL_PROGRAM_2022 = "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb"
SOLEND_PROGRAM = "So1endDq2YkqhipRh3WViPa8hdiSpxWy6z3Z6tMCpAo"
SOL_MINT = "So11111111111111111111111111111111111111112"
USDC_MINT_SOL = "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v"
JUP_MINT = "JUPyiwrYJFskUPiHa7hkeR8VUtAeFoSYbKedZNsDvCN"
JLUSDS_MINT = "j14XLJZSVMcUYpAfajdZRpnfHUpJieZHS4aPektLWvh"
FRAGSOL_MINT = "FRAGSEthVFL7fdqM8hxfxkfCZzUvmg21cqPJVvC1qdbo"
# Fragmetric fund account (the fragSOL mint authority). Its
# one_receipt_token_as_sol field (u64 LE at offset 200, lamports per
# whole fragSOL) is the redemption rate — verified Dec 6, 2026:
# 1,149,398,100 = 1.1493981 SOL/fragSOL, matching a live third-party
# mint Dec 4 (0.011 SOL -> 0.009570336 fragSOL). Layout from the
# published restaking IDL (fragmetric-labs/solana-anchor-go):
# discriminator @0, receipt_token_mint @120, supply @192, rate @200.
FRAGMETRIC_PROGRAM = "fragnAis7Bp6FTsMoa6YcH8UffhEw43Ph79qAiK3iF3"
FRAGSOL_FUND_ACCOUNT = "3TK9fNePM4qdKC4dwvDe8Bamv14prDqdVfuANxPeiryb"
FRAG_FUND_DISCRIMINATOR = bytes([49, 104, 168, 214, 134, 180, 173, 154])
# Solend cToken exchange rates: LIVE from the Solend API
# (api.solend.fi/v1/reserves?scope=all&deployment=production,
# cTokenExchangeRate keyed by reserve pubkey — verified keyless
# Dec 6, 2026: main-market USDC 1.319353, SOL 1.197442, USDS
# 1.152481; the July-implied 1.302 and the par 1.0 floors for
# cSOL/cUSDS are retired). Rate unreadable/implausible -> UNPRICED.
SOLEND_API = SAVE_API  # Save (ex-Solend); api.solend.fi still mirrors this

COINGECKO_URL = (
    "https://api.coingecko.com/api/v3/simple/price"
    "?ids=usd-coin,tether,ethereum,lido-staked-ether,ethena-staked-usde,"
    "syrupusdc,morpho,coinbase-wrapped-staked-eth,optimism,hyperliquid,"
    "the-open-network,solana,electronic-usd,coinbase-wrapped-btc,linea,"
    "starknet,pax-gold,matic-network,wrapped-bitcoin,arbitrum"
    "&vs_currencies=usd"
    "&include_last_updated_at=true"
)
DEFILLAMA_COINS = "https://coins.llama.fi/prices/current/"
DEFILLAMA_YIELDS = "https://yields.llama.fi/pools"
DEFILLAMA_HISTORICAL = "https://coins.llama.fi/prices/historical/{ts}/{key}"

# Positions that were already in the July 2026 snapshot (existence only
# — NEVER used for invested amounts). Used solely for the "≤ 2026-07-23"
# date fallback where tx history cannot be fetched.
JULY_SNAPSHOT_ASSETS = {"TON-SLP", "LP", "GRAM/USDT LP", "YT USDT-SLP"}

# Structural risk flags — documented, ongoing, real. Nothing else is
# printed as a risk unless a live check fires (see compute_risk).
STRUCTURAL_RISK = {
    "syrupUSDC": "Maple self-lending (Bitquery Nov 2026: 70% of loans to affiliates)",
    "eUSD": "basket 50% Morpho exposure (Gauntlet vaults)",
}
SPAM = {"1", "FAM", "PAP", "PORT", "ՍꓢⅮТ"}  # dust/poison tokens

GAPS = [
    "AsterDEX — in-app only, account privacy blocks keyless reads",
    "Lighter — API returns empty; perps in-app only",
    "jUSDC (Veranta) — contract unresolved; DeBank only",
    "Uniswap V3 NFT positions — needs NPM reads; manual",
    "Polygon POL staking + USDR — contracts unresolved; manual",
    "CAKE / AERO / SEAM / EXTRA / PENDLE / GRAIL / LIT dust — contracts not in registry; Rabby returns [] and is not called",
    "DeDust / Coffee LP — priced via TonAPI (currencies=usd); invested n/d (LP deposit amounts need pool tx parsing)",
    "fragSOL — priced at the Fragmetric fund-account redemption rate (one_receipt_token_as_sol /1e9; verified Dec 6, 2026 = 1.1493981 SOL); rate updates periodically on-chain; exit-queue fee not deducted; rate unreadable -> row UNPRICED, never 1x SOL",
    "fUSDT/syrupUSDC/sUSDe (Ethereum) — priced at on-chain ERC-4626 convertToAssets NAV x underlying price (Dec 6, 2026: syrupUSDC 1.196668, sUSDe 1.261921, fUSDT 1.220153); CoinGecko market price is fallback only, labelled. Base syrupUSDC/sUSDe are bridged — market price, labelled",
    "Morpho vault APY — REST apy-averages when present, else n/d",
    "Morpho invested on Base — Morpho REST position/activity (Blockscout 403; Routescan is Ethereum-only)",
    "TON-SLP invested — n/d (TonAPI TON-SLP history returns only 3 transfers netting to 0 — mints not visible; check in the Storm app)",
    "Solend exchange rates — LIVE from api.solend.fi cTokenExchangeRate per reserve pubkey (Dec 6, 2026 main market: USDC 1.319353, SOL 1.197442, USDS 1.152481); API down or rate implausible -> row UNPRICED, never the retired July 1.302 / par 1.0 floors; cSOL shares are lamports (÷1e9, not 1e6)",
    "Save/Solend live shares come from obligation tx history (cToken minted − burned), never from depositedAmount. Mismatches print as warnings; unverifiable history prints an unpriced row.",
    "Beefy / Seamless / Velodrome — historical only, NOT covered: no registry contracts, no news feed (only SEAM dust is named); a live balance there is manual until contracts are verified",
    "Polygon — no balance registry (native POL would misprice as ETH); Morpho/Merkl scan chain 137, POL staking + USDR manual",
    "DeBank is EVM-only (never for SOL/TON); Solana prices use Jupiter Price v3 (v2 is 404)",
    "1inch API is key-gated; Ethereum trade history via Routescan tokentx",
    "DefiLlama Save USDC TVL is available cash — cross-check api.save.finance deposits and api.kamino.finance",
    "Keyless Zerion returns HTTP 402 — not called",
]


def get_json(url, data=None, timeout=20, retries=2):
    headers = dict(UA)
    body = None
    if data is not None:
        body = json.dumps(data).encode()
        headers["Content-Type"] = "application/json"
    last = None
    for _ in range(retries + 1):
        try:
            req = urllib.request.Request(url, data=body, headers=headers)
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.load(r)
        except Exception as e:
            last = e
            time.sleep(2)
    raise last


def rpc(url, method, params, timeout=20):
    """JSON-RPC with retries on RPC-level errors too (a 429 comes back
    as HTTP 200 with an "error" body — get_json alone would return it
    and the ["result"] lookup would raise a bare KeyError)."""
    last = None
    for attempt in range(4):
        try:
            d = get_json(url, {"jsonrpc": "2.0", "id": 1, "method": method,
                               "params": params}, timeout=timeout)
        except Exception as e:
            last = e
            time.sleep(2 * (attempt + 1))
            continue
        if "result" in d:
            return d["result"]
        err = d.get("error") or {}
        # -32602 is an invalid param — retrying never helps.
        if err.get("code") == -32602:
            raise Exception(f"RPC error {method}: {err}")
        last = Exception(f"RPC error {method}: {err}")
        time.sleep(2 * (attempt + 1))
    raise last


def sol_rpc(method, params, timeout=20):
    """Solana RPC with per-method routing: getBalance via publicnode
    (mainnet-beta 429s it from this VM), token/program reads via
    mainnet-beta (publicnode blocks getTokenAccountsByOwner)."""
    if method == "getBalance":
        urls = [SOL_RPC_BALANCE, SOL_RPC]
    else:
        urls = [SOL_RPC, SOL_RPC_BALANCE]
    last = None
    for url in urls:
        try:
            return rpc(url, method, params, timeout=timeout)
        except Exception as e:
            last = e
    raise last


def fmt_bal(b):
    if b == 0:
        return "0"
    if abs(b) >= 1000:
        return f"{b:,.2f}"
    if abs(b) >= 1:
        return f"{b:,.4f}"
    return f"{b:.8f}".rstrip("0").rstrip(".")


def fmt_usd(u):
    return "n/d" if u is None else f"${u:,.2f}"


def fmt_apr(a):
    return "n/d" if a is None else f"{a:.2f}%"


def b58encode(b):
    """Base58 encode bytes (stdlib only — no base58 module)."""
    alphabet = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"
    n = int.from_bytes(b, "big")
    s = ""
    while n:
        n, r = divmod(n, 58)
        s = alphabet[r] + s
    return "1" * (len(b) - len(b.lstrip(b"\x00"))) + s


def b58decode(s):
    """Base58 decode to bytes (stdlib only). Solana instruction
    `data` is base58, not base64 — decoding it as base64 silently
    produces garbage instruction enums."""
    alphabet = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"
    n = 0
    for c in s:
        n = n * 58 + alphabet.index(c)
    b = n.to_bytes((n.bit_length() + 7) // 8, "big") if n else b""
    return b"\x00" * (len(s) - len(s.lstrip("1"))) + b


def iso_date(ts):
    return datetime.fromtimestamp(ts, timezone.utc).date().isoformat()


class Deposits:
    """Total invested, one uniform rule: the underlying the wallet sent
    INTO the protocol, read from tx history. Results cached 7 days in
    a JSON file (private cache, never in the repo); --refresh-deposits
    forces a live re-read. Every method returns a dict:
    {net, first, n_dep, n_wd, unit} where net is the NET underlying
    sent in (deposits minus withdrawals), first is the first-deposit
    date (YYYY-MM-DD) or None, unit is the underlying token symbol."""

    TTL = 7 * 86400

    def __init__(self, cache_path, refresh=False):
        self.cache_path = os.path.expanduser(cache_path)
        self.refresh = refresh
        self.cache = {}
        self.notes = []
        try:
            with open(self.cache_path) as f:
                self.cache = json.load(f)
        except Exception:
            self.cache = {}
        self._evm_scans = {}
        self._hl = {}
        self._sol_flows = {}  # obligation/ATA addr -> {mint: {...}}
        self._sol_failures = {}  # addr -> count of tx fetches that failed
        self._sol_txs = {}  # addr -> (txs_by_sig, failed, n_sigs, truncated, sig_error)

    def save(self):
        try:
            os.makedirs(os.path.dirname(self.cache_path), exist_ok=True)
            with open(self.cache_path, "w") as f:
                json.dump(self.cache, f)
        except Exception as e:
            self.notes.append(f"deposit cache save failed: {e}")

    def _cached(self, key, fn):
        if not self.refresh:
            e = self.cache.get(key)
            if e and time.time() - e.get("at", 0) <= self.TTL:
                return e["val"]
        val = fn()
        self.cache[key] = {"val": val, "at": time.time()}
        return val

    def hist_price(self, chain, addr, date_str):
        """Price of a token at noon UTC on date_str (DefiLlama, keyless)."""
        if not date_str:
            return None
        key = f"hist:{chain}:{addr}@{date_str}"
        if not self.refresh:
            e = self.cache.get(key)
            if e and time.time() - e.get("at", 0) <= self.TTL:
                return e["val"]
        try:
            ts = int(datetime.strptime(date_str, "%Y-%m-%d")
                     .replace(tzinfo=timezone.utc).timestamp()) + 43200
            d = get_json(DEFILLAMA_HISTORICAL.format(ts=ts, key=f"{chain}:{addr}"),
                         timeout=20)
            p = float(d["coins"][f"{chain}:{addr}"]["price"])
        except Exception as e:
            self.notes.append(f"historical price {chain}:{addr[:10]} {date_str} failed: {e}")
            return None
        self.cache[key] = {"val": p, "at": time.time()}
        return p

    # ---------------- EVM (Routescan Ethereum tokentx) ----------------

    def evm_scan(self, wallet):
        """All token transfers for the wallet, oldest first. One scan
        per wallet, reused for every EVM invested derivation.
        Blockscout is 403 here; Routescan is the keyless Ethereum
        replacement. Other EVM chains have no Routescan tokentx."""
        if wallet in self._evm_scans:
            return self._evm_scans[wallet]
        out = []
        for page in range(1, 31):
            url = (f"{ROUTESCAN_ETH}?module=account&action=tokentx"
                   f"&address={wallet}&page={page}&offset=100&sort=asc")
            try:
                d = get_json(url, timeout=30, retries=4)
            except Exception as e:
                self.notes.append(f"Routescan tokentx {wallet[:10]}… p{page} failed: {e}")
                break
            res = d.get("result") or []
            if not isinstance(res, list):
                break
            out += [t for t in res if isinstance(t, dict)]
            if len(res) < 100:
                break
        self._evm_scans[wallet] = out
        return out

    def evm_net_to(self, wallet, underlying, vault, decimals, unit):
        """Net underlying sent to `vault` minus received back."""
        def compute():
            txs = self.evm_scan(wallet)
            w, v, u = wallet.lower(), vault.lower(), underlying.lower()
            deps = [t for t in txs if (t.get("contractAddress") or "").lower() == u
                    and (t.get("to") or "").lower() == v]
            reds = [t for t in txs if (t.get("contractAddress") or "").lower() == u
                    and (t.get("from") or "").lower() == v]
            dsum = sum(int(t["value"]) for t in deps) / 10 ** decimals
            rsum = sum(int(t["value"]) for t in reds) / 10 ** decimals
            first = iso_date(int(deps[0]["timeStamp"])) if deps else None
            return {"net": dsum - rsum, "first": first,
                    "n_dep": len(deps), "n_wd": len(reds), "unit": unit}
        return self._cached(f"evm_net_to:{wallet}:{vault}", compute)

    def evm_mints(self, wallet, token, decimals, unit):
        """Net mints from 0x0 minus outgoing (e.g. stETH: ETH in)."""
        def compute():
            txs = self.evm_scan(wallet)
            w, c = wallet.lower(), token.lower()
            mints = [t for t in txs if (t.get("contractAddress") or "").lower() == c
                     and (t.get("from") or "").lower() == ZERO
                     and (t.get("to") or "").lower() == w]
            outs = [t for t in txs if (t.get("contractAddress") or "").lower() == c
                    and (t.get("from") or "").lower() == w]
            msum = sum(int(t["value"]) for t in mints) / 10 ** decimals
            osum = sum(int(t["value"]) for t in outs) / 10 ** decimals
            first = iso_date(int(mints[0]["timeStamp"])) if mints else None
            return {"net": msum - osum, "first": first,
                    "n_dep": len(mints), "n_wd": len(outs), "unit": unit}
        return self._cached(f"evm_mints:{wallet}:{token}", compute)

    # ---------------- Hyperliquid ----------------

    def hl_data(self, wallet):
        if wallet in self._hl:
            return self._hl[wallet]
        d = {"ledger": [], "fills": [], "meta": {}, "pair": {}}
        try:
            d["ledger"] = get_json(HYPERLIQUID_INFO,
                {"type": "userNonFundingLedgerUpdates", "user": wallet})
        except Exception as e:
            self.notes.append(f"HL ledger {wallet[:10]}… failed: {e}")
        try:
            d["fills"] = get_json(HYPERLIQUID_INFO,
                                  {"type": "userFills", "user": wallet})
        except Exception as e:
            self.notes.append(f"HL fills {wallet[:10]}… failed: {e}")
        try:
            meta = get_json(HYPERLIQUID_INFO, {"type": "spotMeta"})
            d["meta"] = {t["index"]: t["name"] for t in meta.get("tokens", [])}
            d["pair"] = {u["index"]: u["tokens"][0]
                         for u in meta.get("universe", [])}
        except Exception as e:
            self.notes.append(f"HL spotMeta failed: {e}")
        self._hl[wallet] = d
        return d

    def hl_vault(self, wallet, vault):
        """Net USDC into the HLP vault, from the HL ledger."""
        def compute():
            d = self.hl_data(wallet)
            deps = [x for x in d["ledger"]
                    if (x.get("delta") or {}).get("type") == "vaultDeposit"
                    and (x["delta"].get("vault") or "").lower() == vault.lower()]
            wds = [x for x in d["ledger"]
                   if (x.get("delta") or {}).get("type") == "vaultWithdraw"
                   and (x["delta"].get("vault") or "").lower() == vault.lower()]
            dep = sum(float(x["delta"].get("usdc") or 0) for x in deps)
            wd = sum(float(x["delta"].get("usdc") or 0) for x in wds)
            first = iso_date(min(x["time"] for x in deps) / 1000) if deps else None
            return {"net": dep - wd, "first": first,
                    "n_dep": len(deps), "n_wd": len(wds), "unit": "USDC"}
        return self._cached(f"hl_vault:{wallet}:{vault}", compute)

    def hl_spot_net(self, wallet, coin):
        """Net USD spent on spot buys minus sells for `coin` (fills).
        Only spot pairs (coin "@N"); perp fills are excluded — a perp
        has no deposit principal. userFills returns the full history
        for these wallets (13 and 9 fills); if the API truncates,
        invested is understated."""
        def compute():
            d = self.hl_data(wallet)
            net, first, n = 0.0, None, 0
            for f in d["fills"]:
                c = f.get("coin") or ""
                if not c.startswith("@"):
                    continue
                name = d["meta"].get(d["pair"].get(int(c[1:])))
                if name != coin:
                    continue
                net += float(f["sz"]) * float(f["px"]) \
                    if f.get("side") == "B" else -float(f["sz"]) * float(f["px"])
                n += 1
                dt = iso_date(f["time"] / 1000)
                if first is None or dt < first:
                    first = dt
            return {"net": net, "first": first, "n_dep": n, "n_wd": 0,
                    "unit": "USDC"}
        return self._cached(f"hl_spot:{wallet}:{coin}", compute)

    # ---------------- Solana ----------------

    def _sol_obligation_txs(self, addr):
        """All txs touching `addr` (a Solend obligation or a
        receipt-token account), fetched once per run and shared by
        the invested and live-share derivations. Returns
        (txs_by_sig, failed, n_sigs, truncated, sig_error).
        Signatures are paginated (limit 1000, `before` cursor);
        truncated is True only if the page cap (20 pages) is hit.
        A failed signature fetch returns sig_error and an empty
        dict — callers must say so, never pretend the history is
        complete."""
        if addr in self._sol_txs:
            return self._sol_txs[addr]
        txs, failed, n_sigs, truncated, sig_error = {}, 0, 0, False, None
        try:
            sigs = []
            before = None
            for _ in range(20):
                params = [addr, {"limit": 1000}]
                if before:
                    params[1]["before"] = before
                page = sol_rpc("getSignaturesForAddress", params) or []
                sigs.extend(s["signature"] for s in page)
                if len(page) < 1000:
                    break
                before = page[-1]["signature"]
            else:
                truncated = True
        except Exception as e:
            sig_error = e
            sigs = []
        n_sigs = len(sigs)
        for s in sigs:
            try:
                tx = sol_rpc("getTransaction",
                             [s, {"encoding": "jsonParsed",
                                  "maxSupportedTransactionVersion": 0}],
                             timeout=30)
            except Exception:
                failed += 1
                continue
            time.sleep(0.25)  # stay under the public RPC rate limit
            if tx:
                txs[s] = tx
            else:
                # getTransaction returned a null result (dropped
                # response, pruned tx) — that is a FAILED fetch, not
                # an absent tx. Counting it as failed keeps
                # solend_tx_shares honest: verified=False → unpriced
                # row, never a silent $0. (Dec 5, 2026: a full run
                # skipped the Sep 10, 2025 Solend deposit this way
                # and printed the live $16,666 cUSDC position as $0.)
                failed += 1
        out = (txs, failed, n_sigs, truncated, sig_error)
        self._sol_txs[addr] = out
        return out

    def sol_wallet_flows(self, addr, wallet):
        """Net underlying sent in, from the txs touching `addr`
        (a Solend obligation or a receipt-token account). Per mint:
        {"net": net_sent_in (positive), "first": first_deposit_date,
        "txs": [(date, sent_in_amount), ...] for per-date pricing}.
        Wallet-owned accounts only; native SOL deltas are principal
        only — the tx fee and rent for accounts created in the tx
        are added back (see below), and sub-0.01 residue is noise."""
        if addr in self._sol_flows:
            return self._sol_flows[addr]
        flows = {}
        txs, failed, _n, _trunc, sig_error = self._sol_obligation_txs(addr)
        if sig_error is not None:
            self.notes.append(f"Solana signatures {addr[:10]}… failed: {sig_error}")
        for s, tx in txs.items():
            meta = tx.get("meta") or {}
            dt = iso_date(tx["blockTime"]) if tx.get("blockTime") else None
            keys = tx["transaction"]["message"]["accountKeys"]
            widx = next((i for i, k in enumerate(keys)
                         if (k.get("pubkey") if isinstance(k, dict) else k) == wallet),
                        None)
            if widx is not None and meta.get("preBalances") and meta.get("postBalances"):
                d = (meta["postBalances"][widx] - meta["preBalances"][widx]) / 1e9
                # The tx fee and rent for accounts created in this tx
                # ride inside the wallet's native delta — neither is
                # deposit principal. Add both back when the wallet
                # paid (it is the fee payer) so the flow is principal
                # only. Dec 6, 2026: fragSOL's first deposit delta
                # was -3.43740804 SOL = 3.4 deposit + 0.03740304 rent
                # (3 created accounts) + 0.000005 fee; counting rent
                # overstated invested and faked a negative staking
                # yield.
                def _pk(k):
                    return k.get("pubkey") if isinstance(k, dict) else k
                if keys and _pk(keys[0]) == wallet:
                    d += (meta.get("fee") or 0) / 1e9
                    d += sum(post for pre, post in zip(
                        meta["preBalances"], meta["postBalances"])
                        if pre == 0 and post > 0) / 1e9
                if abs(d) > 0.01:
                    self._acc_flow(flows, "SOL", d, dt)
            pre = {(b["accountIndex"], b["mint"]):
                   float(b["uiTokenAmount"]["amount"]) / 10 ** b["uiTokenAmount"]["decimals"]
                   for b in (meta.get("preTokenBalances") or [])
                   if b.get("owner") == wallet}
            post = {(b["accountIndex"], b["mint"]):
                    float(b["uiTokenAmount"]["amount"]) / 10 ** b["uiTokenAmount"]["decimals"]
                    for b in (meta.get("postTokenBalances") or [])
                    if b.get("owner") == wallet}
            for k in set(pre) | set(post):
                d = post.get(k, 0) - pre.get(k, 0)
                if abs(d) < 0.000001:
                    continue
                self._acc_flow(flows, k[1], d, dt)
        self._sol_flows[addr] = flows
        self._sol_failures[addr] = failed
        if failed:
            self.notes.append(f"Solana tx fetches for {addr[:10]}… "
                              f"failed: {failed} of {n_sigs} — "
                              f"invested from this account is partial or n/d")
        return flows

    def solend_tx_shares(self, obl):
        """Live cToken shares per reserve for a Solend obligation,
        derived from the obligation's own tx history — NEVER from
        depositedAmount. For each tx: the cToken mint is the
        non-underlying mint whose total balance across all accounts
        changed (underlying mints net to zero — they only move
        between accounts — while mints/burns do not); it is
        attributed to a reserve via the Solend deposit/withdraw
        instruction in the same tx (enum in this program version:
        14 = deposit, 15 = withdraw; older versions used 4/5;
        instruction data is base58; accounts[2] is the reserve).
        Returns {"by_reserve": {reserve_b58: net_shares_int},
        "verified": bool, "reason": str|None, "failed": int,
        "n_sigs": int, "unattributed": {mint: net_shares}}.
        verified is False when the signature list or any tx fetch
        failed, the list was truncated, or some cToken movement
        could not be attributed to a single reserve — the caller
        must then say exactly what is unverified and must NOT fall
        back to depositedAmount (that field is provably stale: Dec
        5, 2026 it listed a phantom duplicate USDC entry and three
        stale entries for positions fully withdrawn Sep 10-14,
        2025 — see SKILL.md)."""
        under = {USDC_MINT_SOL, SOL_MINT, USDS_MINT_SOL}
        txs, failed, n_sigs, truncated, sig_error = \
            self._sol_obligation_txs(obl)
        out = {"by_reserve": {}, "verified": True, "reason": None,
               "failed": failed, "n_sigs": n_sigs, "unattributed": {}}
        if sig_error is not None:
            out.update(verified=False,
                       reason=f"signature fetch failed: {sig_error}")
            return out
        if truncated:
            out.update(verified=False,
                       reason="signature list truncated at the page cap — history incomplete")
            return out
        if failed:
            out.update(verified=False,
                       reason=f"{failed} of {n_sigs} tx fetches failed — history incomplete")
            return out
        for sig, tx in txs.items():
            try:
                keys = tx["transaction"]["message"]["accountKeys"]
            except Exception:
                continue

            def _addr(k):
                return k.get("pubkey") if isinstance(k, dict) else k

            reserves = []
            groups = [tx["transaction"]["message"]["instructions"]]
            for g in (tx.get("meta") or {}).get("innerInstructions") or []:
                groups.append(g.get("instructions", []))
            for ixs in groups:
                for ix in ixs:
                    if _addr(ix.get("programId")) != SOLEND_PROGRAM:
                        continue
                    raw = b58decode(ix.get("data") or "")
                    if not raw or raw[0] not in (14, 15, 4, 5):
                        continue
                    accts = ix.get("accounts", [])
                    if len(accts) < 3:
                        continue
                    a2 = accts[2]
                    res = keys[a2] if isinstance(a2, int) else a2
                    res = _addr(res)
                    if res and res not in reserves:
                        reserves.append(res)
            meta = tx.get("meta") or {}
            net = {}
            pre = {b["accountIndex"]: b
                   for b in meta.get("preTokenBalances") or []}
            post = {b["accountIndex"]: b
                    for b in meta.get("postTokenBalances") or []}
            for i in set(pre) | set(post):
                a, b = pre.get(i), post.get(i)
                pa = int(a["uiTokenAmount"]["amount"]) if a else 0
                pb = int(b["uiTokenAmount"]["amount"]) if b else 0
                if pb != pa:
                    m = (b or a)["mint"]
                    net[m] = net.get(m, 0) + (pb - pa)
            ct = {m: v for m, v in net.items() if m not in under and v}
            if not ct:
                continue
            if len(reserves) == 1:
                r = reserves[0]
                for v in ct.values():
                    out["by_reserve"][r] = out["by_reserve"].get(r, 0) + v
            else:
                for m, v in ct.items():
                    out["unattributed"][m] = \
                        out["unattributed"].get(m, 0) + v
        if out["unattributed"]:
            out.update(verified=False,
                       reason="cToken movement in tx(s) with no single reserve to attribute it to: " +
                       ", ".join(f"{m[:10]}… {v:,}"
                                 for m, v in out["unattributed"].items()))
        return out

    @staticmethod
    def _acc_flow(flows, mint, delta, dt):
        # delta negative = wallet sent out (a deposit); store net SENT IN.
        # txs keep SIGNED amounts (deposits positive, withdrawals
        # negative) so the USD value nets correctly too.
        e = flows.setdefault(mint, {"net": 0.0, "first": None, "txs": []})
        e["net"] += -delta
        if dt:
            e["txs"].append((dt, -delta))
            if delta < 0 and (e["first"] is None or dt < e["first"]):
                e["first"] = dt

    def sol_mint_flow(self, addr, wallet, mint):
        """Net underlying sent in for one mint, from an account's txs.
        Returns {"net", "first", "txs": [(date, amount), ...]}.
        If every tx fetch failed the flow is empty and the result
        carries "error" — a silent $0 would be worse than n/d."""
        def compute():
            flows = self.sol_wallet_flows(addr, wallet)
            f = flows.get(mint, {"net": 0.0, "first": None, "txs": []})
            failed = self._sol_failures.get(addr, 0)
            out = {"net": f["net"], "first": f["first"], "txs": f["txs"],
                   "n_dep": sum(1 for _, a in f["txs"] if a > 0),
                   "n_wd": sum(1 for _, a in f["txs"] if a < 0),
                   "unit": "SOL" if mint == "SOL" else mint[:8]}
            if not f["txs"] and failed:
                out["error"] = (f"{failed} tx fetches failed (RPC rate "
                                "limit) — retry with --refresh-deposits")
            elif failed:
                out["partial"] = failed
            return out
        # v2: Dec 6, 2026 rent/fee add-back in sol_wallet_flows —
        # v1 cached values count account rent as invested.
        return self._cached(f"sol_flow:v2:{addr}:{mint}", compute)

    def sol_usd_at_deposit(self, chain, addr, txs):
        """USD value of per-tx flows, each priced at its own date
        (DefiLlama historical, cached). txs are SIGNED (deposits
        positive, withdrawals negative) so the value nets correctly."""
        total = 0.0
        for dt, amt in txs:
            p = self.hist_price(chain, addr, dt)
            if p is None:
                return None
            total += amt * p
        return total

    # ---------------- TON ----------------

    def ton_usdt_vault(self, wallet):
        """Net USDT into the Storm USDT vault (USDT jetton history,
        deduped by event_id)."""
        def compute():
            vaults = get_json(STORM_VAULTS, timeout=20)
            if isinstance(vaults, dict):
                vaults = vaults.get("vaults") or vaults.get("data") or []
            usdt = next((v for v in vaults
                         if ((v.get("config") or {}).get("asset") or {}).get("name") == "USDT"),
                        None)
            if not usdt:
                return {"net": 0.0, "first": None, "n_dep": 0, "n_wd": 0,
                        "unit": "USDT", "error": "Storm USDT vault not found"}
            vault = ((usdt.get("config") or {}).get("vaultAddress") or "")
            dep = wd = 0.0
            n_dep = n_wd = 0
            first_dep = first_wd = None
            nxt, seen, pages = None, set(), 0
            while pages < 30:
                url = (f"{TONAPI}/accounts/{wallet}/jettons/{TON_USDT_MASTER}"
                       f"/history?limit=100")
                if nxt:
                    url += f"&before_lt={nxt}"
                d = get_json(url, timeout=30)
                evs = d.get("events") or []
                pages += 1
                for e in evs:
                    if e["event_id"] in seen:
                        continue
                    seen.add(e["event_id"])
                    dt = iso_date(e["timestamp"])
                    for a in e.get("actions", []):
                        jt = a.get("JettonTransfer") or {}
                        if not jt:
                            continue
                        amt = int(jt.get("amount") or 0) / 1e6
                        if (jt.get("recipient") or {}).get("address") == vault:
                            dep += amt
                            n_dep += 1
                            if first_dep is None or dt < first_dep:
                                first_dep = dt
                        if (jt.get("sender") or {}).get("address") == vault:
                            wd += amt
                            n_wd += 1
                            if first_wd is None or dt < first_wd:
                                first_wd = dt
                nxt = d.get("next_from")
                if not nxt or not evs:
                    break
            return {"net": dep - wd, "first": first_dep,
                    "n_dep": n_dep, "n_wd": n_wd, "unit": "USDT"}
        return self._cached(f"ton_usdt_vault:{wallet}", compute)


def _solend_asset(mint):
    """(asset, decimals) for a Solend reserve's liquidity mint, or
    None for an unknown mint. cSOL shares are lamports (9 decimals),
    cUSDC/cUSDS shares are 6-decimal. The exchange RATE is resolved
    live per reserve (Lister.solend_rate) — never a constant: the
    retired July 1.302 / par 1.0 floors understated every Solend
    row and are the fragSOL bug class (Dec 6, 2026 audit)."""
    if mint == USDC_MINT_SOL:
        return ("cUSDC", 6)
    if mint == SOL_MINT:
        return ("cSOL", 9)
    if mint == USDS_MINT_SOL:
        return ("cUSDS", 6)
    return None


class Lister:
    def __init__(self, args, deposits):
        self.args = args
        self.D = deposits
        self.rows = []
        self.notes = []
        # External-figure provenance (Dec 6, 2026 audit): every
        # API-sourced price/rate/APY records its source + date;
        # anything older than 7 days is labelled STALE in NOTES.
        # The DeDust "zero fees in 24h" was a July API snapshot
        # shipped in December with no date on it.
        self.price_sources = {}  # source label -> date string
        self.stale_figures = []  # "what (source, date)" strings
        self.today = datetime.now(timezone.utc).date().isoformat()
        self.prices = self.get_prices()

    # ---------- prices ----------

    def note_source(self, source, date=None):
        self.price_sources[source] = date or self.today

    def note_stale(self, what, source, date):
        self.stale_figures.append(f"{what} ({source}, {date})")

    def get_prices(self):
        try:
            d = get_json(COINGECKO_URL, timeout=20) or {}
            self.note_source("CoinGecko market prices")
            # include_last_updated_at: flag any id CoinGecko has not
            # refreshed in >7 days instead of shipping it as live.
            for cg_id, v in d.items():
                ts = (v or {}).get("last_updated_at")
                if ts and time.time() - ts > 7 * 86400:
                    self.note_stale(f"CoinGecko {cg_id}", "CoinGecko",
                                    iso_date(ts))
            return d
        except Exception as e:
            self.notes.append(f"CoinGecko failed: {e} — using DeFiLlama fallback")
            try:
                return get_json(DEFILLAMA_COINS + "ethereum:0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2", timeout=20).get("coins", {})
            except Exception as e2:
                self.notes.append(f"DeFiLlama fallback failed: {e2}")
                return {}

    def price(self, cg_id, fallback=None):
        try:
            return float(self.prices[cg_id]["usd"])
        except Exception:
            return fallback

    def price_llama(self, chain, addr):
        if not hasattr(self, "_llama_cache"):
            self._llama_cache = {}
        key = f"{chain}:{addr}"
        if key in self._llama_cache:
            return self._llama_cache[key]
        try:
            d = get_json(DEFILLAMA_COINS + f"{chain}:{addr}", timeout=20)
            coin = d["coins"][f"{chain}:{addr}"]
            p = float(coin["price"])
            self.note_source("DeFiLlama coins prices")
            ts = coin.get("timestamp")
            if ts and time.time() - ts > 7 * 86400:
                self.note_stale(f"DeFiLlama {key}", "DeFiLlama",
                                iso_date(ts))
        except Exception:
            p = None
        self._llama_cache[key] = p
        return p

    def price_jup(self, mint):
        """Jupiter Price v3 (v2 is HTTP 404). Returns USD or None."""
        if not hasattr(self, "_jup_cache"):
            self._jup_cache = {}
        if mint in self._jup_cache:
            return self._jup_cache[mint]
        p = None
        try:
            d = get_json(JUPITER_PRICE_V3.format(mint), timeout=20)
            row = (d or {}).get(mint) or {}
            if row.get("usdPrice") is not None:
                p = float(row["usdPrice"])
                self.note_source("Jupiter Price v3")
        except Exception as e:
            self.notes.append(f"Jupiter Price v3 {mint[:8]}… failed: {e}")
        self._jup_cache[mint] = p
        return p

    def evm_nav(self, chain, addr, dec):
        """ERC-4626 redemption NAV: convertToAssets(10^dec) / 10^dec,
        underlying units per share, read on-chain. Returns float or
        None. Receipt tokens price at NAV, not market: CoinGecko
        printed syrupUSDC $1.20 vs NAV 1.196668 on Dec 6, 2026, and
        a market price can lag or depeg away from redemption value.
        Implausible NAV (outside 0.5-5) -> None, caller falls back
        to labelled market price, never par."""
        if not hasattr(self, "_nav_cache"):
            self._nav_cache = {}
        key = f"{chain}:{addr}"
        if key in self._nav_cache:
            return self._nav_cache[key]
        nav = None
        try:
            r = rpc(EVM_RPC[chain], "eth_call", [{"to": addr,
                    "data": "0x07a2d13a" + format(10 ** dec, "064x")},
                    "latest"], timeout=30)
            got = int(r, 16) / 10 ** dec
            if 0.5 <= got <= 5.0:
                nav = got
                self.note_source("on-chain ERC-4626 convertToAssets NAV")
            else:
                self.notes.append(
                    f"convertToAssets {addr[:10]}… {chain}: implausible "
                    f"NAV {got} — market-price fallback")
        except Exception as e:
            self.notes.append(
                f"convertToAssets {addr[:10]}… {chain} failed: {e} "
                "— market-price fallback")
        self._nav_cache[key] = nav
        return nav

    def solend_rate(self, reserve_b58):
        """Live cToken exchange rate for a Solend reserve from the
        Solend API (cTokenExchangeRate keyed by reserve pubkey).
        Returns float or None. NEVER a stale/par fallback: the
        retired July 1.302 and par 1.0 floors are the fragSOL bug
        class. Implausible rates (dead markets print 10000+ when
        supply ~0) -> None -> row UNPRICED with the reason."""
        if not hasattr(self, "_solend_rates"):
            self._solend_rates = {}
            try:
                d = get_json(SOLEND_API, timeout=30)
                for item in d.get("results") or []:
                    res = item.get("reserve") or {}
                    pk = res.get("pubkey") or res.get("address")
                    rate = item.get("cTokenExchangeRate")
                    if pk and rate is not None:
                        self._solend_rates[pk] = float(rate)
                self.note_source("Save API cTokenExchangeRate")
            except Exception as e:
                try:
                    d = get_json(
                        "https://api.solend.fi/v1/reserves"
                        "?scope=all&deployment=production", timeout=30)
                    for item in d.get("results") or []:
                        res = item.get("reserve") or {}
                        pk = res.get("pubkey") or res.get("address")
                        rate = item.get("cTokenExchangeRate")
                        if pk and rate is not None:
                            self._solend_rates[pk] = float(rate)
                    self.note_source("Solend API fallback cTokenExchangeRate")
                except Exception as e2:
                    self.notes.append(
                        f"Save/Solend API reserves failed: {e}; {e2} — "
                        "Solend rows UNPRICED, no stale rate")
        rate = self._solend_rates.get(reserve_b58)
        if rate is None or not (0.9 <= rate <= 10.0):
            return None
        return rate

    def fragsol_rate(self):
        """fragSOL redemption rate (SOL per fragSOL) from the
        Fragmetric fund account's one_receipt_token_as_sol field.
        Returns (rate, None) or (None, reason). NEVER falls back to
        1.0: pricing an LST at 1x underlying understated this
        position by ~13% and faked a negative staking yield (Dec 6,
        2026 audit) — token units are not underlying units. The
        account is validated (owner, discriminator, receipt mint)
        so a Fragmetric migration yields UNPRICED, not a wrong
        value."""
        if hasattr(self, "_fragsol_rate"):
            return self._fragsol_rate
        rate, err = None, None
        try:
            r = sol_rpc("getAccountInfo", [FRAGSOL_FUND_ACCOUNT,
                        {"encoding": "base64",
                         "dataSlice": {"offset": 0, "length": 216}}])
            v = (r or {}).get("value")
            if not v:
                err = "fund account not found"
            elif v.get("owner") != FRAGMETRIC_PROGRAM:
                err = f"fund account owner {v.get('owner')} is not the Fragmetric program"
            else:
                raw = base64.b64decode(v["data"][0])
                if len(raw) < 216 or raw[:8] != FRAG_FUND_DISCRIMINATOR:
                    err = "fund account discriminator mismatch"
                elif b58encode(raw[120:152]) != FRAGSOL_MINT:
                    err = "fund account receipt mint is not fragSOL"
                else:
                    got = int.from_bytes(raw[200:208], "little") / 1e9
                    if 1.0 <= got <= 3.0:
                        rate = got
                    else:
                        err = f"implausible rate {got} (outside 1.0-3.0)"
        except Exception as e:
            err = f"fund account read failed: {e}"
        self._fragsol_rate = (rate, err)
        return self._fragsol_rate

    def yields(self):
        try:
            return get_json(DEFILLAMA_YIELDS, timeout=30).get("data", [])
        except Exception as e:
            self.notes.append(f"DefiLlama yields failed: {e}")
            return []

    def crosscheck_lending_tvl(self, ymap):
        """DefiLlama Save TVL is available cash. Cross-check protocol APIs."""
        llama_tvl = None
        if ("save", "USDC") in ymap:
            llama_tvl = ymap[("save", "USDC")][0]
        save_deposits = save_available = None
        try:
            d = get_json(SAVE_API, timeout=30)
            deposits = available = 0.0
            main = "4UpD2fh7xH3VP9QQaXtsS1YY3bxzWhtfpks7FatyKvdY"
            for item in d.get("results") or []:
                res = item.get("reserve") or {}
                liq = res.get("liquidity") or {}
                if liq.get("mintPubkey") != USDC_MINT_SOL:
                    continue
                if res.get("lendingMarket") != main:
                    continue
                avail = float(liq.get("availableAmount") or 0) / 1e6
                borrowed = float(liq.get("borrowedAmountWads") or 0) / 1e18 / 1e6
                available += avail
                deposits += avail + borrowed
            save_available, save_deposits = available, deposits
            self.note_source("Save API USDC deposits")
        except Exception as e:
            self.notes.append(f"Save API TVL cross-check failed: {e}")
        kamino_usdc = None
        try:
            markets = get_json(KAMINO_MARKETS, timeout=20) or []
            primary = next((m for m in markets if m.get("isPrimary")), None)
            if primary and primary.get("lendingMarket"):
                rows = get_json(
                    KAMINO_METRICS.format(market=primary["lendingMarket"]),
                    timeout=20) or []
                usdc_rows = [r for r in rows
                             if (r.get("liquidityToken") or "").upper() == "USDC"]
                if usdc_rows:
                    kamino_usdc = max(float(r.get("totalSupplyUsd") or 0)
                                      for r in usdc_rows)
                    self.note_source("Kamino API USDC supply")
        except Exception as e:
            self.notes.append(f"Kamino API TVL cross-check failed: {e}")
        bits = []
        if llama_tvl is not None:
            bits.append(f"DefiLlama Save USDC TVL ${llama_tvl:,.0f} (available cash)")
        if save_deposits is not None:
            bits.append(f"Save API deposits ${save_deposits:,.0f} "
                        f"(available ${save_available:,.0f})")
        if kamino_usdc is not None:
            bits.append(f"Kamino USDC supply ${kamino_usdc:,.0f}")
        if bits:
            self.notes.append("LENDING TVL CROSS-CHECK: " + "; ".join(bits))
            if (llama_tvl and save_deposits
                    and save_deposits > llama_tvl * 1.5):
                self.notes.append(
                    "WARNING: DefiLlama Save TVL is available cash, not "
                    "total deposits — use Save API deposits for capacity")

    # ---------- row ----------

    def add(self, wallet, chain, protocol, pool, asset, balance, usd, apr,
            ctx=None, risk=""):
        self.rows.append({
            "wallet": wallet, "chain": chain, "protocol": protocol,
            "pool": pool, "asset": asset, "balance": balance, "usd": usd,
            "apr": apr, "risk": risk,
            "invested": None, "invested_usd": None, "deposited": None,
            "ctx": ctx or {},
        })

    # ---------- EVM ----------

    def _max_withdraw_zero(self, chain, vault, wallet):
        """ERC-4626 maxWithdraw(wallet) == 0? True/False, None if the
        call fails. A 0 means no instant redeem right now — the Morpho
        exmUSDC lesson (Dec 5, 2026): the interface is fully present
        while the exit is gated to zero. Never drops or reprices the row."""
        try:
            r = rpc(EVM_RPC[chain], "eth_call", [{"to": vault,
                "data": "0xce96cb77" + "000000000000000000000000" + wallet[2:].lower()},
                "latest"], timeout=30)
            return int(r, 16) == 0
        except Exception as e:
            self.notes.append(f"maxWithdraw {vault[:10]}… {chain} failed: {e}")
            return None

    def check_evm(self, wallet):
        for chain, base in EVM_RPC.items():
            for symbol, addr, dec, cg in EVM_TOKENS.get(chain, []):
                try:
                    r = rpc(base, "eth_call", [{"to": addr,
                        "data": "0x70a08231000000000000000000000000" + wallet[2:].lower()},
                        "latest"], timeout=30)
                    bal = int(r, 16) / 10 ** dec
                except Exception as e:
                    self.notes.append(f"eth_call {symbol} {chain} failed: {e}")
                    continue
                if bal <= 0:
                    continue
                # Price (Dec 6, 2026 audit): ERC-4626 receipts at
                # on-chain convertToAssets NAV x underlying price;
                # everything else CoinGecko market, then DeFiLlama by
                # contract (CoinGecko drops ids intermittently — Dec 4
                # it lost lido-staked-ether). NO static fallback: an
                # undated static price is a stale figure shipped
                # silently. A row is NEVER dropped for a missing
                # price — it stays in the table with usd=None.
                p, psrc = None, None
                if symbol in EVM_4626_VAULTS.get(chain, ()):
                    nav = self.evm_nav(chain, addr, dec)
                    if nav is not None:
                        ucg, uaddr = EVM_4626_UNDERLYING[symbol]
                        up = self.price(ucg) if ucg else None
                        if up is None and uaddr:
                            up = self.price_llama(chain, uaddr)
                        if up is None:
                            up = 1.0
                            self.notes.append(
                                f"{symbol} underlying price n/d — NAV "
                                "valued at par $1.00, labelled")
                        p, psrc = nav * up, f"NAV {nav:.6f} on-chain"
                if p is None:
                    p = self.price(cg) if cg else None
                    psrc = "CoinGecko market" if p else None
                if p is None:
                    p = self.price_llama(chain, addr)
                    psrc = "DeFiLlama market" if p else None
                usd = bal * p if p else None
                if usd is None:
                    self.notes.append(f"price for {symbol} on {chain} n/d "
                                      "— row UNPRICED, no static fallback")
                proto, pool = EVM_PROTOCOL.get(symbol, ("wallet", "token"))
                ctx = {"price_source": psrc}
                if symbol in EVM_4626_VAULTS.get(chain, ()):
                    # ERC-4626 exit gate (Dec 5, 2026): maxWithdraw 0 means
                    # no instant redeem even though the vault interface
                    # is fully present (Morpho exmUSDC proved it).
                    if self._max_withdraw_zero(chain, addr, wallet):
                        ctx["max_withdraw_zero"] = True
                self.add(wallet, chain, proto, pool, symbol, bal, usd, None,
                         ctx=ctx)

        # native ETH on each EVM chain
        for chain, base in EVM_RPC.items():
            try:
                r = rpc(base, "eth_getBalance", [wallet, "latest"], timeout=30)
                bal = int(r, 16) / 1e18
            except Exception as e:
                self.notes.append(f"eth_getBalance {chain} failed: {e}")
                continue
            if bal <= 0.001:
                continue
            p = self.price("ethereum") or self.price_llama("ethereum", WETH_CONTRACT)
            self.add(wallet, chain, "wallet", "native", "ETH", bal,
                     bal * p if p else None, None)

        # Rabby returns [] and keyless Zerion returns 402 — not called.
        # Discovery is the verified registry + Morpho REST + protocol APIs.

    def _morpho_pages(self, path):
        rows, cursor = [], None
        while True:
            url = MORPHO_API + path
            if cursor:
                sep = "&" if "?" in url else "?"
                url = f"{url}{sep}cursor={cursor}"
            data = get_json(url, timeout=20)
            rows.extend(data.get("data") or [])
            cursor = data.get("cursor")
            if not cursor:
                break
        return rows

    def check_morpho(self, wallet):
        chain_name = {1: "ethereum", 8453: "base", 42161: "arbitrum",
                      10: "optimism", 137: "polygon"}
        for version, path in (
            ("v1", f"/v0/vaults-v1/users/{wallet}/positions?limit=100"),
            ("v2", f"/v0/vaults-v2/users/{wallet}/positions?limit=100"),
        ):
            try:
                rows = self._morpho_pages(path)
            except Exception as e:
                self.notes.append(f"Morpho REST {version} positions failed: {e}")
                continue
            for row in rows:
                shares_raw = float(row.get("shares") or 0)
                assets_raw = float(row.get("assets") or 0)
                if shares_raw <= 0:
                    continue
                chain_id = int(row.get("chain_id") or 0)
                chain = chain_name.get(chain_id, str(chain_id))
                vault_addr = row.get("vault_address")
                asset = "vault"
                decimals = 6
                if vault_addr:
                    try:
                        meta_path = (f"/v0/vaults-v1/{chain_id}:{vault_addr}"
                                     if version == "v1"
                                     else f"/v0/vaults-v2/{chain_id}:{vault_addr}")
                        meta = get_json(MORPHO_API + meta_path, timeout=20)
                        md = meta.get("data") or {}
                        asset = md.get("symbol") or md.get("name") or asset
                        asset_info = md.get("asset") or {}
                        if asset_info.get("decimals") is not None:
                            decimals = int(asset_info["decimals"])
                    except Exception as e:
                        self.notes.append(
                            f"Morpho {version} vault metadata {vault_addr} failed: {e}")
                assets = assets_raw / (10 ** decimals)
                usd = assets  # stable vaults; labelled if asset is not a $1 stable
                self.note_source(f"Morpho REST {version} positions")
                share_price = (assets / (shares_raw / 1e18)
                               if shares_raw and assets else None)
                ctx = {"share_price": share_price, "vault": vault_addr,
                       "morpho_version": version}
                if vault_addr and self._max_withdraw_zero(chain, vault_addr, wallet):
                    ctx["max_withdraw_zero"] = True
                self.add(wallet, chain, "Morpho", "vault", asset,
                         shares_raw / 1e18, usd, None, ctx=ctx)
        try:
            blue = self._morpho_pages(
                f"/v0/blue/users/{wallet}/positions?limit=100")
            for m in blue:
                self.notes.append(
                    f"Morpho Blue position on {wallet[:10]}… "
                    f"market {m.get('market_id', '?')} — see SKILL.md")
        except Exception as e:
            self.notes.append(f"Morpho Blue positions failed: {e}")

    def check_hyperliquid(self, wallet):
        try:
            st = get_json(HYPERLIQUID_INFO, {"type": "clearinghouseState",
                                             "user": wallet})
        except Exception as e:
            self.notes.append(f"Hyperliquid state {wallet[:10]}… failed: {e}")
            return
        # spot pair index: universe entry -> base token index. l2Book
        # takes "@<pair index>" — "HYPE-SPOT" 500s (verified Dec 4).
        pair_of_token = {}
        try:
            meta = get_json(HYPERLIQUID_INFO, {"type": "spotMeta"})
            for u in meta.get("universe", []):
                pair_of_token[u["tokens"][0]] = u["index"]
        except Exception as e:
            self.notes.append(f"Hyperliquid spotMeta {wallet[:10]}… failed: {e}")
        # Spot balances live in spotClearinghouseState, NOT in
        # clearinghouseState (Dec 4 bug: reading spotState from the
        # perps response returned nothing and lost every spot row).
        try:
            spot_st = get_json(HYPERLIQUID_INFO,
                               {"type": "spotClearinghouseState",
                                "user": wallet})
        except Exception as e:
            self.notes.append(f"Hyperliquid spot state {wallet[:10]}… failed: {e}")
            spot_st = {}
        # spot
        for b in (spot_st.get("balances") or []):
            sym = b.get("coin")
            bal = float(b.get("total") or 0)
            if bal <= 0 or sym in SPAM:
                continue
            if sym == "USDC":
                self.add(wallet, "hyperliquid", "Hyperliquid", "spot", "USDC",
                         bal, bal, None)
                continue
            price = None
            pair = pair_of_token.get(b.get("token"))
            if pair is None:
                self.notes.append(f"HL spot {sym}: no pair index in spotMeta")
            else:
                try:
                    m = get_json(HYPERLIQUID_INFO,
                                 {"type": "l2Book", "coin": f"@{pair}"})
                    ask = float(m["levels"][0][0]["px"]) if m["levels"][0] else None
                    bid = float(m["levels"][1][0]["px"]) if m["levels"][1] else None
                    price = ((ask + bid) / 2) if ask and bid else None
                except Exception as e:
                    self.notes.append(f"HL l2Book @{pair} ({sym}) failed: {e}")
            self.add(wallet, "hyperliquid", "Hyperliquid", "spot", sym, bal,
                     bal * price if price else None, None,
                     ctx={"hl_coin": sym, "token_id": b.get("token")})
        # perps — margin + liquidation price. Withdrawable is cash.
        pos = st.get("assetPositions") or []
        wd = st.get("withdrawable")
        if wd:
            wd = float(wd)
            if wd > 0:
                self.add(wallet, "hyperliquid", "Hyperliquid", "perps",
                         "USDC", wd, wd, None)
        for p in pos:
            pp = p.get("position") or {}
            if not pp:
                continue
            coin = pp.get("coin")
            margin = float(pp.get("marginUsed") or 0)
            upl = float(pp.get("unrealizedPnl") or 0)
            liq = pp.get("liquidationPx")
            risk = (f"liquidation ${liq} (current ${pp.get('entryPx')})"
                    if liq else "")
            self.add(wallet, "hyperliquid", "Hyperliquid", "perps",
                     f"{coin}/PERP", margin, margin + upl, None,
                     ctx={"margin": margin}, risk=risk)
        # HLP vault
        try:
            eqs = get_json(HYPERLIQUID_INFO,
                           {"type": "userVaultEquities", "user": wallet})
            for e in eqs:
                vault = e.get("vaultAddress")
                if not vault:
                    continue
                eq = float(e.get("equity") or 0)
                if eq <= 0:
                    continue
                apr = None
                try:
                    vd = get_json(HYPERLIQUID_INFO,
                                  {"type": "vaultDetails", "vaultAddress": vault})
                    apr = float((vd.get("apr") or 0)) * 100
                    self.note_source("Hyperliquid vaultDetails equity/APR")
                except Exception:
                    pass
                self.add(wallet, "hyperliquid", "Hyperliquid", "HLP",
                         "HLP", eq, eq, apr,
                         ctx={"vault": vault, "equity": eq})
        except Exception as e:
            self.notes.append(f"Hyperliquid vaults {wallet[:10]}… failed: {e}")

    def check_merkl(self, wallet):
        # Claimable is amount − claimed, per token per chain.
        # The cumulative `amount` field alone overstates claimable
        # after a full claim.
        # `pending` is earned-but-not-yet-in-a-Merkle-root, NOT
        # claimable, and is ignored. Claimed totals are kept as a
        # NOTES line (not rows) so they stay visible without
        # double-counting the total — claimed tokens already sit in
        # the wallet balances.
        claimed_by_sym = {}
        claimed_by_reason = {}
        for chain_id in MERKL_CHAINS:
            try:
                # /v4/users/<addr>/rewards — the /v4/rewards?user=
                # endpoint 400s (verified Dec 4). Returns a LIST of
                # chain objects, each with a "rewards" array.
                d = get_json(f"https://api.merkl.xyz/v4/users/{wallet}"
                             f"/rewards?chainId={chain_id}",
                             timeout=20)
            except Exception:
                continue
            for ch in (d if isinstance(d, list) else []):
                chain = ch.get("chainId")
                chain_name = {1: "ethereum", 8453: "base", 42161: "arbitrum",
                              10: "optimism", 137: "polygon"}.get(chain, str(chain))
                for r in (ch.get("rewards") or []):
                    # amount/claimed are RAW units — divide by the
                    # token's decimals (Dec 4 bug: multiplying the raw
                    # amount by the price printed $292 trillion of
                    # eUSD). Compare in raw integer units so a fully
                    # claimed reward is exactly zero, not float dust.
                    dec = 10 ** int((r.get("token") or {}).get("decimals") or 18)
                    try:
                        raw = int(r.get("amount") or 0)
                        raw_claimed = int(r.get("claimed") or 0)
                    except (TypeError, ValueError):
                        raw = int(float(r.get("amount") or 0))
                        raw_claimed = int(float(r.get("claimed") or 0))
                    sym = r.get("token", {}).get("symbol")
                    price = r.get("token", {}).get("price")
                    claimed = raw_claimed / dec
                    claimed_usd = (claimed * price) if price else (
                        claimed if sym == "USDC" else None)
                    if claimed_usd:
                        claimed_by_sym[sym] = (claimed_by_sym.get(sym) or 0) + claimed_usd
                    # Breakdown reasons: a compensation campaign
                    # (e.g. `resolv-compensation`) is identified here,
                    # not at the top level — the top level only carries
                    # the token totals.
                    for b in (r.get("breakdowns") or []):
                        reason = b.get("reason")
                        if not reason:
                            continue
                        try:
                            b_claimed = int(b.get("claimed") or 0) / dec
                        except (TypeError, ValueError):
                            b_claimed = float(b.get("claimed") or 0) / dec
                        b_usd = (b_claimed * price) if price else (
                            b_claimed if sym == "USDC" else None)
                        if b_usd:
                            claimed_by_reason[reason] = (
                                claimed_by_reason.get(reason) or 0) + b_usd
                    if raw - raw_claimed <= 0:
                        continue
                    amount = (raw - raw_claimed) / dec
                    if price:
                        self.note_source("Merkl API token prices")
                    usd = (amount * price) if price else None
                    if usd is None:
                        if sym == "USDC":
                            usd = amount
                    self.add(wallet, chain_name, "Merkl", "claimable rewards",
                             sym, amount, usd, None,
                             ctx={"claimed": claimed,
                                  "claimed_usd": claimed_usd})
        claimed_total = sum(claimed_by_sym.values())
        if claimed_total > 0:
            parts = ", ".join(f"{s} ${v:,.2f}"
                              for s, v in sorted(claimed_by_sym.items())
                              if v > 0.005)
            self.notes.append(
                f"Merkl {wallet[:6]}…{wallet[-4:]}: ${claimed_total:,.2f} "
                f"already claimed ({parts}) — not counted in the total; "
                f"only the still-claimable remainder is listed above.")
        # Link compensation payouts to their position rows: the loss
        # and its compensation stay visible together in the table.
        # Only linked when this wallet actually holds the vault row —
        # no invented links. check_merkl runs after check_morpho, so
        # the row already exists; compute_risk keeps a pre-set risk.
        for reason, (vault, incident, name) in MERKL_COMPENSATION_LINKS.items():
            amt = claimed_by_reason.get(reason)
            if not amt:
                continue
            for row in self.rows:
                if row["wallet"] != wallet:
                    continue
                if (row["ctx"].get("vault") or "").lower() != vault.lower():
                    continue
                note = (f"Merkl {name} compensation ${amt:,.2f} claimed "
                        f"— see {incident}")
                row["risk"] = ((row["risk"] + "; " + note)
                               if row["risk"] else note)
                break

    # ---------- TON ----------

    def check_ton(self, wallet):
        try:
            info = get_json(f"{TONAPI}/accounts/{wallet}", timeout=20)
        except Exception as e:
            self.notes.append(f"TonAPI account {wallet[:10]}… failed: {e}")
            return
        bal = float(info.get("balance") or 0) / 1e9
        if bal > 0.01:
            p = self.price("the-open-network") or self.price_llama(
                "ton", "EQAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAM9c")
            self.add(wallet, "ton", "wallet", "native", "TON", bal,
                     bal * p if p else None, None)
        try:
            jet = get_json(f"{TONAPI}/accounts/{wallet}/jettons?limit=1000"
                           "&currencies=usd", timeout=20)
        except Exception as e:
            self.notes.append(f"TonAPI jettons {wallet[:10]}… failed: {e}")
            return
        # Storm vaults first: LP jetton master -> (asset name, rate, APR).
        # rate is the SLP redemption rate in nano units (USDT-SLP
        # 1344481991 = 1.344481991 USDT per SLP). rate/apr live at the
        # TOP level of the vault object, NOT in config (Dec 4 bug:
        # reading them from config returned None and left every SLP
        # unpriced).
        storm = {}
        try:
            vaults = get_json(STORM_VAULTS, timeout=20)
            if isinstance(vaults, dict):
                vaults = vaults.get("vaults") or vaults.get("data") or []
            for v in vaults:
                cfg = v.get("config") or {}
                master = cfg.get("lpJettonMaster")
                name = (cfg.get("asset") or {}).get("name")
                if master and name:
                    storm[master] = (name, float(v.get("rate") or 0) / 1e9,
                                     float((v.get("apr") or {}).get("year") or 0) or None)
        except Exception as e:
            self.notes.append(f"Storm vaults API failed: {e}")
        ton_price = self.price("the-open-network") or self.price_llama(
            "ton", "EQAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAM9c")
        for j in (jet.get("balances") or []):
            symbol = (j.get("jetton") or {}).get("symbol")
            # The real USDT jetton on TON is symbolled "USD₮"
            # (U+20AE) — normalize it, or it never matches the cash
            # branch and the table shows a homoglyph name.
            if symbol == "USD₮":
                symbol = "USDT"
            amount = float(j.get("balance") or 0) / 10 ** int(
                (j.get("jetton") or {}).get("decimals") or 9)
            if amount <= 0.001:
                continue
            price = (j.get("price") or {}).get("prices", {}).get("USD")
            # Spam / poison jettons: no price (None or 0) and a scammy
            # name (unlock / frozen / gramevent / homoglyph "USD₮"
            # / $BLUM / TSLA), or TonAPI's own blacklist flag. The
            # REAL USDT is whitelisted and priced, so the price check
            # keeps it. "GRAM" alone is NOT a spam signal — the Coffee
            # DEX LP token is "GRAM/USDT LP" and is a real position.
            ver = (j.get("jetton") or {}).get("verification")
            if ver == "blacklist":
                continue
            if (price is None or price == 0) and any(
                    s in (symbol or "").upper()
                    for s in ("UNLOCK", "FROZEN", "GRAMEVENT", "USD₮",
                              "SWPG", "$BLUM", "TSLA", "UNFREEZE")):
                continue
            master = (j.get("jetton") or {}).get("address")
            proto, pool, apr = "wallet", "token", None
            # Storm SLP prices at the Storm API redemption rate,
            # PREFERRED over TonAPI's jetton price (Dec 6, 2026
            # audit: a TonAPI snapshot once shipped "zero fees"
            # months stale; redemption rate is the claim value).
            # TonAPI price is fallback only, labelled in NOTES.
            if master in storm:
                name, rate, apr = storm[master]
                proto, pool = "Storm", f"{name}-SLP"
                if rate:
                    under = 1.0 if name == "USDT" else ton_price
                    if under:
                        price = rate * under
                        self.note_source("Storm vaults API rate/APR")
            elif symbol in ("USDT-SLP", "TON-SLP"):
                name = symbol.split("-")[0]
                proto, pool = "Storm", symbol
                rate = next((r for n, r, a in storm.values() if n == name),
                            None)
                apr = next((a for n, r, a in storm.values() if n == name),
                           None)
                if rate:
                    under = 1.0 if name == "USDT" else ton_price
                    if under:
                        price = rate * under
                        self.note_source("Storm vaults API rate/APR")
                elif price is not None:
                    self.notes.append(
                        f"{symbol}: Storm API rate missing — TonAPI "
                        f"jetton price used, fetched {self.today}, "
                        "unverified freshness")
            elif symbol == "LP":
                proto, pool = "DeDust", "LP"
                if price is not None:
                    self.note_source("TonAPI jetton prices (DeDust/Coffee LP)")
            elif symbol == "GRAM/USDT LP":
                proto, pool = "Coffee", "LP"
                if price is not None:
                    self.note_source("TonAPI jetton prices (DeDust/Coffee LP)")
            self.add(wallet, "ton", proto, pool, symbol, amount,
                     amount * price if price else None, apr)

    # ---------- Solana ----------

    def _solend_price(self, asset, bal, rate):
        """USD value of a Solend live balance: shares x LIVE
        cTokenExchangeRate x underlying price. rate None (API down /
        implausible) -> None -> UNPRICED row; never the retired
        July/par floors. cSOL's rate multiplies the SOL price (the
        old code dropped the rate entirely — fragSOL class)."""
        if rate is None:
            return None
        if asset == "cSOL":
            sol_p = self.price("solana") or self.price_llama("solana", SOL_MINT)
            return bal * rate * sol_p if sol_p else None
        if asset == "cUSDS":
            usds_p = self.price_llama("solana", USDS_MINT_SOL)
            if usds_p is None:
                usds_p = 1.0
                self.notes.append("USDS price n/d — cUSDS valued at "
                                  "par $1.00, labelled")
            return bal * rate * usds_p
        usdc_p = self.price("usd-coin") or 1.0
        return bal * rate * usdc_p

    def _solend_reserve_mint(self, reserve_b58):
        """Liquidity mint of a Solend reserve account (bytes 42..74
        of the raw account data), or None if it cannot be read.
        getAccountInfo with encoding=jsonParsed does NOT parse
        Solend-owned accounts — read the raw bytes."""
        try:
            r = sol_rpc("getAccountInfo", [reserve_b58, {"encoding": "base64"}])
            if not r.get("value"):
                return None
            raw = base64.b64decode(r["value"]["data"][0])
            return b58encode(raw[42:74])
        except Exception as e:
            self.notes.append(f"Solend reserve {reserve_b58[:10]}… failed: {e}")
            return None

    def check_sol(self, wallet):
        try:
            bal = sol_rpc("getBalance", [wallet])
            bal = int(bal.get("value", 0)) / 1e9
        except Exception as e:
            self.notes.append(f"Solana balance {wallet[:10]}… failed: {e}")
            bal = 0
        if bal > 0.001:
            p = (self.price("solana") or self.price_jup(SOL_MINT)
                 or self.price_llama("solana", SOL_MINT))
            self.add(wallet, "solana", "wallet", "native", "SOL", bal,
                     bal * p if p else None, None)

        acct_map = {}
        for prog in (SOL_PROGRAM_SPL, SOL_PROGRAM_2022):
            try:
                r = sol_rpc("getTokenAccountsByOwner",
                            [wallet, {"programId": prog},
                             {"encoding": "jsonParsed"}])
            except Exception as e:
                self.notes.append(f"getTokenAccountsByOwner {prog[:12]} failed: {e}")
                continue
            for a in (r.get("value") or []):
                info = a["account"]["data"]["parsed"]["info"]
                mint = info.get("mint")
                bal = float(info.get("tokenAmount", {}).get("uiAmount") or 0)
                if bal <= 0:
                    continue
                acct_map.setdefault(mint, []).append(
                    (a["pubkey"], bal, prog))
        for mint, accts in acct_map.items():
            bal = sum(b for _, b, _ in accts)
            ata = accts[0][0]
            if mint == USDC_MINT_SOL:
                self.add(wallet, "solana", "wallet", "token", "USDC", bal, bal, None)
            elif mint == JUP_MINT:
                p = (self.price_jup(mint)
                     or self.price_llama("solana", mint))
                self.add(wallet, "solana", "wallet", "token", "JUP", bal,
                         bal * p if p else None, None)
            elif mint == JLUSDS_MINT:
                # CoinGecko has no listing. Prefer Jupiter v3, then
                # DefiLlama by mint.
                p = (self.price_jup(mint)
                     or self.price_llama("solana", mint))
                self.add(wallet, "solana", "wallet", "token", "jlUSDS", bal,
                         bal * p if p else None, None, ctx={"ata": ata})
            elif mint == FRAGSOL_MINT:
                # LST: value = balance x redemption rate x SOL price.
                # Pricing at 1x SOL (the old code) understated the
                # position ~13% and faked a negative staking yield
                # (Dec 6, 2026 audit). Rate unreadable -> UNPRICED
                # row with the reason, never a silent 1x fallback.
                p = self.price("solana") or self.price_llama("solana", SOL_MINT)
                rate, rate_err = self.fragsol_rate()
                if rate is None:
                    self.notes.append(
                        f"fragSOL redemption rate unreadable ({rate_err}) "
                        "— row UNPRICED, never priced at 1x SOL")
                    self.add(wallet, "solana", "Fragmetric", "restaking",
                             "fragSOL", bal, None, None, ctx={"ata": ata})
                else:
                    self.notes.append(
                        f"fragSOL priced at redemption rate {rate:.7f} SOL "
                        "(Fragmetric fund account one_receipt_token_as_sol)")
                    self.add(wallet, "solana", "Fragmetric", "restaking",
                             "fragSOL", bal,
                             bal * rate * p if p else None, None,
                             ctx={"ata": ata, "rate": rate})
            else:
                self.notes.append(f"SOL token {mint[:8]}… balance {bal} — unknown mint")

        # Solend obligations — getProgramAccounts, memcmp offset 42 = wallet.
        # An obligation holds up to 10 deposit entries; offset 202 = first
        # reserve (32 bytes), shares = u64 LE at reserve+32, stride 88.
        try:
            accts = sol_rpc("getProgramAccounts", [SOLEND_PROGRAM, {
                "encoding": "base64",
                "filters": [{"memcmp": {"offset": 42, "bytes": wallet}},
                            {"dataSize": 1300}]}])
        except Exception as e:
            self.notes.append(f"Solend getProgramAccounts failed: {e}")
            accts = []
        for a in accts or []:
            data = base64.b64decode(a["account"]["data"][0])
            obl = a["pubkey"]
            # Group on-chain entries by reserve. depositedAmount is
            # UNTRUSTED — Dec 5, 2026 it listed a phantom duplicate
            # USDC entry (the single Sep 10, 2025 deposit, duplicated
            # by the Sep 25 router-mediated withdrawal) and stale
            # entries for positions fully withdrawn Sep 10-14, 2025
            # (u64::MAX withdrawals moved the tokens but never
            # cleared the field). Live shares come from the
            # obligation's tx history (D.solend_tx_shares); the
            # on-chain field is only compared against it, never
            # trusted on its own.
            onchain = {}  # reserve_b58 -> {"mint": str, "shares": int}
            for i in range(10):
                # Entry layout (verified Dec 4 against the known
                # shares): reserve pubkey at 204+88i, cToken shares
                # = u64 LE at 236+88i. Reading the reserve at 202
                # (2 bytes early) returns garbage pubkeys and
                # astronomic shares — that was the Dec 4 bug.
                base = 204 + 88 * i
                if base + 40 > len(data):
                    break
                reserve = data[base:base + 32]
                if reserve == b"\x00" * 32:
                    continue
                shares = int.from_bytes(data[base + 32:base + 40], "little")
                if shares == 0:
                    continue
                reserve_b58 = b58encode(reserve)
                mint = self._solend_reserve_mint(reserve_b58)
                if mint is None:
                    continue
                e = onchain.setdefault(reserve_b58, {"mint": mint, "shares": 0})
                e["shares"] += shares
            if not onchain:
                continue
            live = self.D.solend_tx_shares(obl)
            for reserve_b58, e in onchain.items():
                spec = _solend_asset(e["mint"])
                if spec is None:
                    self.notes.append(f"Solend reserve {reserve_b58[:10]}… "
                                      f"mint {e['mint'][:8]}… unknown")
                    continue
                asset, dec = spec
                rate = self.solend_rate(reserve_b58)
                if rate is None:
                    self.notes.append(
                        f"Solend {asset} reserve {reserve_b58[:10]}…: "
                        "live cTokenExchangeRate unreadable/implausible "
                        "— row UNPRICED, never a stale/par rate")
                if not live["verified"]:
                    # Never fall back to depositedAmount: the row is
                    # unpriced and the note says exactly what is
                    # unverified.
                    self.notes.append(
                        f"Solend {obl[:10]}… {asset}: live UNVERIFIED — "
                        f"{live['reason']} — depositedAmount "
                        f"{e['shares']:,} sh NOT trusted, row unpriced")
                    self.add(wallet, "solana", "Solend", "lending", asset,
                             None, None, None,
                             ctx={"obligation": obl, "rate": rate,
                                  "unverified": True})
                    continue
                tx_shares = live["by_reserve"].get(reserve_b58, 0)
                if tx_shares != e["shares"]:
                    self.notes.append(
                        f"Solend {obl[:10]}… {asset}: on-chain "
                        f"depositedAmount {e['shares']:,} sh vs tx-history "
                        f"{tx_shares:,} sh — live from tx history "
                        f"(phantom/stale entries ignored)")
                if tx_shares <= 0:
                    if e["shares"] > 0:
                        self.notes.append(
                            f"Solend {obl[:10]}… {asset}: tx history shows "
                            f"0 live shares — stale entry, live $0")
                    continue
                bal = tx_shares / 10 ** dec
                self.add(wallet, "solana", "Solend", "lending", asset,
                         bal, self._solend_price(asset, bal, rate), None,
                         ctx={"obligation": obl, "rate": rate})
            if live["verified"]:
                # Reverse staleness: tx history shows live shares for
                # a reserve with no on-chain entry at all (entry
                # cleared while shares remain).
                for reserve_b58, tx_shares in live["by_reserve"].items():
                    if reserve_b58 in onchain or tx_shares <= 0:
                        continue
                    mint = self._solend_reserve_mint(reserve_b58)
                    if mint is None:
                        continue
                    spec = _solend_asset(mint)
                    if spec is None:
                        self.notes.append(f"Solend reserve {reserve_b58[:10]}… "
                                          f"mint {mint[:8]}… unknown")
                        continue
                    asset, dec = spec
                    rate = self.solend_rate(reserve_b58)
                    if rate is None:
                        self.notes.append(
                            f"Solend {asset} reserve {reserve_b58[:10]}…: "
                            "live cTokenExchangeRate unreadable/implausible "
                            "— row UNPRICED, never a stale/par rate")
                    self.notes.append(
                        f"Solend {obl[:10]}… {asset}: on-chain entry "
                        f"missing but tx history shows {tx_shares:,} live "
                        f"shares — row from tx history")
                    bal = tx_shares / 10 ** dec
                    self.add(wallet, "solana", "Solend", "lending", asset,
                             bal, self._solend_price(asset, bal, rate), None,
                             ctx={"obligation": obl, "rate": rate})

    # ---------- invested / date / risk ----------

    def invested_for(self, r):
        """(invested_display, invested_usd_or_None, date_display).
        One uniform rule: net underlying the wallet sent INTO the
        protocol, from tx history. Wallet stables are cash."""
        w, asset, proto, pool = r["wallet"], r["asset"], r["protocol"], r["pool"]
        D = self.D

        # Merkl rewards: nothing was deposited.
        if proto == "Merkl":
            return "$0.00 (rewards — nothing deposited)", 0.0, "— (rewards)"

        # Wallet stables are cash: invested = current balance.
        # Merkl claimable rewards are handled above ($0 invested).
        if asset in ("USDC", "USDT", "eUSD"):
            usd = r["usd"]
            if usd is None:
                return "n/d — price n/d", None, "— (cash)"
            return f"${usd:,.2f} (wallet balance)", usd, "— (cash)"

        # Perps: current margin committed, not historical principal.
        if asset.endswith("/PERP"):
            m = r["ctx"].get("margin")
            if m is None:
                return "n/d — margin unknown", None, "— (open position)"
            return f"${m:,.2f} (current margin)", m, "— (open position)"

        def txs_disp(d, unit):
            if d["n_wd"]:
                return f"${d['net']:,.2f} {unit} (net, {d['n_dep']} dep, {d['n_wd']} wd)"
            return f"${d['net']:,.2f} {unit} ({d['n_dep']} dep)"

        if asset == "syrupUSDC":
            d = D.evm_net_to(w, USDC_CONTRACT, SYRUP_ROUTER, 6, "USDC")
            return txs_disp(d, "USDC"), d["net"], d["first"] or "n/d"
        if asset == "fUSDT":
            d = D.evm_net_to(w, USDT_CONTRACT, FLUID_PROXY, 6, "USDT")
            return txs_disp(d, "USDT"), d["net"], d["first"] or "n/d"
        if asset == "sUSDe":
            d = D.evm_net_to(w, USDE_CONTRACT, SUSDE_CONTRACT, 18, "USDe")
            return txs_disp(d, "USDe"), d["net"], d["first"] or "n/d"
        if asset == "stETH":
            d = D.evm_mints(w, STETH_CONTRACT, 18, "ETH")
            r["ctx"]["invested_underlying"] = (d["net"], "ETH")
            usd = None
            if d["first"]:
                p = D.hist_price("ethereum", WETH_CONTRACT, d["first"])
                usd = d["net"] * p if p else None
            disp = f"{d['net']:.4f} ETH" + (f" ≈ ${usd:,.2f}" if usd else "") \
                + f" ({d['n_dep']} mint)"
            return disp, usd, d["first"] or "n/d"
        if proto == "Morpho" or asset == "exmUSDC":
            vault = (r.get("ctx") or {}).get("vault")
            version = (r.get("ctx") or {}).get("morpho_version") or "v1"
            chain_id = {"ethereum": 1, "base": 8453, "arbitrum": 42161,
                        "optimism": 10, "polygon": 137}.get(r["chain"])
            if vault and chain_id:
                try:
                    path = (f"/v0/vaults-{version}/{chain_id}:{vault}"
                            f"/users/{w}/position/activity")
                    data = get_json(MORPHO_API + path, timeout=20)
                    events = data.get("data") or []
                    deps = [e for e in events
                            if str(e.get("type") or e.get("action") or "")
                            .lower() in ("deposit", "supply", "")]
                    if events:
                        first = None
                        for e in events:
                            ts = e.get("timestamp") or e.get("block_timestamp")
                            if ts:
                                first = iso_date(int(ts)) if str(ts).isdigit() else str(ts)[:10]
                                break
                        return (f"Morpho REST activity ({len(events)} events)",
                                None, first or "n/d")
                except Exception as e:
                    self.notes.append(
                        f"Morpho activity {vault[:10]}… failed: {e}")
            return ("n/d — Morpho REST activity unavailable; "
                    "Base tokentx has no keyless Routescan route"), None, "n/d"
        if asset == "HLP":
            d = D.hl_vault(w, r["ctx"].get("vault"))
            return txs_disp(d, "USDC"), d["net"], d["first"] or "n/d"
        if proto == "Hyperliquid" and pool == "spot" and asset in ("HYPE", "USOL", "UPUMP"):
            d = D.hl_spot_net(w, asset)
            if not d["n_dep"]:
                return "n/d — no fills found for this coin", None, "n/d"
            return f"${d['net']:,.2f} (net buy fills, {d['n_dep']} fills)", \
                d["net"], d["first"] or "n/d"
        if proto == "Solend":
            obl = r["ctx"].get("obligation")
            flows = D.sol_wallet_flows(obl, w)
            failed = D._sol_failures.get(obl, 0)
            mint = {"cUSDC": USDC_MINT_SOL, "cUSDS": USDS_MINT_SOL,
                    "cSOL": "SOL"}[asset]
            f = flows.get(mint, {"net": 0.0, "first": None, "txs": []})
            net, first = f["net"], f["first"]
            if not f["txs"] and failed:
                return (f"n/d — {failed} tx fetches failed (RPC rate "
                        "limit) — retry with --refresh-deposits"), None, "n/d"
            partial = f" (≈, {failed} tx fetches failed — partial)" if failed else ""
            if net < 0:
                # Live shares exist but the fetched txs show a net
                # OUTFLOW — the fetched history is partial (failed
                # fetches) or a deposit path is missing. Flag it, do
                # not invent a deposit.
                return (f"${net:,.2f} (net outflow in the fetched txs — "
                        f"history may be partial; see notes){partial}"), net, first or "n/d"
            if asset == "cSOL":
                r["ctx"]["invested_underlying"] = (net, "SOL")
                # Net is ~0 (3.00 SOL in, 3.00 out) while the cSOL
                # shares live on — the deposit-date USD of the gross
                # flows (~$662 in, ~$738 out) is meaningless for a
                # ~zero net. Show the net in SOL at the CURRENT price.
                sol_p = self.price("solana")
                n_dep = sum(1 for _, a in f["txs"] if a > 0)
                n_wd = sum(1 for _, a in f["txs"] if a < 0)
                usd = net * sol_p if (sol_p and net > 0) else None
                disp = f"{net:.4f} SOL" + (f" ≈ ${usd:,.2f}" if usd else "") \
                    + f" (net flow: {n_dep} dep, {n_wd} wd){partial}"
                return disp, usd, first or "n/d"
            unit = {"cUSDC": "USDC", "cUSDS": "USDS"}[asset]
            return (f"${net:,.2f} {unit} (net flow){partial}", net,
                    first or "n/d")
        if asset == "fragSOL":
            d = D.sol_mint_flow(r["ctx"].get("ata"), w, "SOL")
            if d.get("error"):
                return f"n/d — {d['error']}", None, "n/d"
            r["ctx"]["invested_underlying"] = (d["net"], "SOL")
            usd = D.sol_usd_at_deposit("solana", SOL_MINT, d["txs"])
            partial = f" (≈, {d['partial']} tx fetches failed — partial)" \
                if d.get("partial") else ""
            disp = f"{d['net']:.4f} SOL" + (f" ≈ ${usd:,.2f}" if usd else "") \
                + f" (net flow){partial}"
            return disp, usd, d["first"] or "n/d"
        if asset == "jlUSDS":
            # Minted with USDS (Sky), not USDC — the ATA's single tx
            # shows USDS −1,237.02 (verified Dec 4).
            d = D.sol_mint_flow(r["ctx"].get("ata"), w, USDS_MINT_SOL)
            if d.get("error"):
                return f"n/d — {d['error']}", None, "n/d"
            partial = f" (≈, {d['partial']} tx fetches failed — partial)" \
                if d.get("partial") else ""
            return f"${d['net']:,.2f} USDS (net flow){partial}", d["net"], \
                d["first"] or "n/d"
        if asset == "USDT-SLP":
            d = D.ton_usdt_vault(w)
            if d.get("error"):
                return f"n/d — {d['error']}", None, "n/d"
            return txs_disp(d, "USDT"), d["net"], d["first"] or "n/d"

        # Known n/d cases, each with its specific reason.
        nd_reasons = {
            "TON-SLP": ("TonAPI TON-SLP history returns only 3 transfers "
                        "netting to 0 — mints not visible; check in the Storm app"),
            "LP": "LP deposit amounts need pool tx parsing — check in the DeDust app",
            "GRAM/USDT LP": ("LP deposit amounts need pool tx parsing — "
                             "check in the Coffee app"),
            "YT USDT-SLP": "expired yield token (Sep 1, 2025); principal was locked SLP",
            "DOFA": "dust — no deposit tx tracked",
            "TONRAGE": "dust — no deposit tx tracked",
            "cbETH": "received as transfer-in — purchase tx not in this wallet's history",
            "MAX": "received as transfer-in, no purchase price",
            "MORPHO": "wallet token — no deposit tx; cost basis needs trade history",
            "PAXG": "wallet token — no deposit tx; cost basis needs trade history",
            "OP": "wallet token — no deposit tx; cost basis needs trade history",
            "LINEA": "wallet token — no deposit tx; cost basis needs trade history",
            "STRK": "wallet token — no deposit tx; cost basis needs trade history",
            "POL": "wallet token — no deposit tx; cost basis needs trade history",
            "JUP": "wallet token — no deposit tx; cost basis needs trade history",
            "ETH": "wallet ETH — no deposit tx; cost basis needs trade history",
            "SOL": "wallet SOL — no deposit tx; cost basis needs trade history",
            "TON": "wallet TON — no deposit tx; cost basis needs trade history",
            "USDT": "wallet token — no deposit tx; cost basis needs trade history",
            "wSOL": "wallet token — no deposit tx",
        }
        if asset in nd_reasons:
            date = "n/d"
            if asset in JULY_SNAPSHOT_ASSETS:
                date = ("≤ 2026-07-23 (in Jul 2026 snapshot; "
                        "deposit txs not derivable)")
            return f"n/d — {nd_reasons[asset]}", None, date
        return "n/d — no deposit method wired for this position", None, "n/d"

    def compute_risk(self, r, state):
        """Real risks only. Live checks from watch.py state baselines
        + the two structural flags. Everything else: "—"."""
        flags = []
        asset, proto = r["asset"], r["protocol"]
        if asset in STRUCTURAL_RISK:
            flags.append(STRUCTURAL_RISK[asset])
        # perp liquidation price (from the listing itself)
        if r["risk"]:
            flags.append(r["risk"])
        # peg: USDC/USDT/eUSD outside $0.98–$1.02
        if asset in ("USDC", "USDT", "eUSD") and r["balance"] and r["usd"] is not None:
            p = r["usd"] / r["balance"]
            if not (0.98 <= p <= 1.02):
                flags.append(f"DEPEG: ${p:.4f}")
        # stETH / cbETH ratio
        if asset in ("stETH", "cbETH"):
            eth_p = self.price("ethereum")
            st_p = None
            if asset == "stETH":
                st_p = self.price("lido-staked-ether")
            else:
                st_p = self.price("coinbase-wrapped-staked-eth")
            if eth_p and st_p and st_p / eth_p < 0.98:
                flags.append(f"{asset}/ETH {st_p / eth_p:.4f} (< 0.98)")
        # NAV moves vs yesterday (watch.py state baselines)
        prices = state.get("prices", {})
        if asset == "syrupUSDC" and prices.get("syrupusdc"):
            cur = self.price("syrupusdc")
            if cur:
                ch = (cur / prices["syrupusdc"] - 1) * 100
                if ch < -2:
                    flags.append(f"NAV {ch:.1f}% vs yesterday")
        if asset == "sUSDe" and prices.get("susde"):
            cur = self.price("ethena-staked-usde")
            if cur:
                ch = (cur / prices["susde"] - 1) * 100
                if ch < -2:
                    flags.append(f"NAV {ch:.1f}% vs yesterday")
        # ERC-4626 exit gate (Dec 5, 2026): maxWithdraw 0 means no instant
        # redeem right now. For Maple/Fluid the queue/DEX alternative may
        # still exist; for Morpho exmUSDC Dec 5 it meant fully blocked.
        if r["ctx"].get("max_withdraw_zero"):
            flags.append("NO INSTANT REDEEM: maxWithdraw 0")
        if asset == "exmUSDC":
            sp = r["ctx"].get("share_price")
            base = state.get("morpho_share_price")
            if sp and base and sp / base - 1 < -0.01:
                flags.append(f"share price {(sp / base - 1) * 100:.1f}% vs yesterday")
        if asset == "HLP":
            base = (state.get("hlp_baseline") or {}).get(r["ctx"].get("vault"))
            eq = r["ctx"].get("equity")
            if base and eq and eq / base - 1 < -0.02:
                flags.append(f"equity {(eq / base - 1) * 100:.1f}% vs yesterday")
        return "; ".join(flags) if flags else "—"

    # ---------- validation (Dec 6, 2026 article audit) ----------

    # Stable-denominated lending/vault rows: current USD below net
    # invested USD means negative yield — depeg, collateral loss,
    # a yield strip, or a denominator/units error. Always flagged,
    # never shipped silently (Storm USDT-SLP -1.8% was a FIVA strip
    # eating a +7.7% pool gain; the flag is the prompt to find out).
    LENDING_ASSETS = {"syrupUSDC", "sUSDe", "fUSDT", "jlUSDS",
                      "cUSDC", "cUSDS", "USDT-SLP", "HLP", "exmUSDC"}
    # Raw token + its receipt on the same wallet: price exposure
    # counted once in any write-up (the article's TON row duplicated
    # Storm TON-SLP). Stables excluded — dollar exposure is additive.
    RAW_RECEIPT_PAIRS = [("TON", "TON-SLP"), ("ETH", "stETH"),
                         ("ETH", "cbETH"), ("SOL", "fragSOL"),
                         ("SOL", "cSOL")]

    def validate(self):
        """Mechanical common-sense checks over the finished rows.
        Findings go to NOTES as VALIDATION lines; nothing is
        repriced or dropped here — a flag means investigate before
        quoting the figure."""
        def wl(w):
            return w[:6] + "…" + w[-4:]
        for r in self.rows:
            ctx = r["ctx"]
            # (i) Yield + Price = Total where a split exists.
            y, p, t = (ctx.get("yield_pct"), ctx.get("price_pct"),
                       ctx.get("total_pct"))
            if None not in (y, p, t) and abs(y + p - t) > 0.15:
                self.notes.append(
                    f"VALIDATION split-sum: {wl(r['wallet'])} {r['asset']} "
                    f"Yield {y:+.1f}% + Price {p:+.1f}% != Total {t:+.1f}%")
            # (ii) negative staking yield: underlying claim vs
            # underlying invested (units, not USD — price moves are
            # not yield). fragSOL claim = balance x redemption rate;
            # stETH is rebasing, claim = balance; cSOL claim =
            # shares x live rate.
            inv_u = ctx.get("invested_underlying")
            if inv_u and r["balance"]:
                amt, unit = inv_u
                claim = None
                if r["asset"] == "fragSOL" and ctx.get("rate"):
                    claim = r["balance"] * ctx["rate"]
                elif r["asset"] == "stETH":
                    claim = r["balance"]
                elif r["asset"] == "cSOL" and ctx.get("rate"):
                    claim = r["balance"] * ctx["rate"]
                if claim is not None and amt > 0 and claim < amt * 0.999:
                    self.notes.append(
                        f"VALIDATION RED FLAG negative staking yield: "
                        f"{wl(r['wallet'])} {r['asset']} claim "
                        f"{claim:.4f} {unit} < invested {amt:.4f} {unit} "
                        "— staking pays positive; investigate units/"
                        "rate/denominator before quoting")
            # (ii) negative lending/vault yield in USD.
            if (r["asset"] in self.LENDING_ASSETS
                    and r["usd"] is not None
                    and r["invested_usd"] not in (None, 0)
                    and r["usd"] < r["invested_usd"] * 0.995):
                pct = (r["usd"] / r["invested_usd"] - 1) * 100
                self.notes.append(
                    f"VALIDATION RED FLAG negative lending/vault yield: "
                    f"{wl(r['wallet'])} {r['asset']} current "
                    f"${r['usd']:,.2f} vs net invested "
                    f"${r['invested_usd']:,.2f} ({pct:+.1f}%) — "
                    "investigate depeg/collateral/strip/denominator "
                    "before quoting")
        # (iii) duplicate raw+receipt exposure per wallet.
        by_wallet = {}
        for r in self.rows:
            by_wallet.setdefault(r["wallet"], set()).add(r["asset"])
        for w, assets in by_wallet.items():
            for raw, receipt in self.RAW_RECEIPT_PAIRS:
                if raw in assets and receipt in assets:
                    self.notes.append(
                        f"VALIDATION duplicate-exposure check: "
                        f"{wl(w)} holds both {raw} and its receipt "
                        f"{receipt} — count {raw} price exposure once "
                        "in any write-up, one position one row")
        # (iv) price-source provenance + STALE labels.
        if self.price_sources:
            parts = ", ".join(f"{s} ({d})" for s, d in
                              sorted(self.price_sources.items()))
            self.notes.append(f"price sources: {parts}")
        for s in self.stale_figures:
            self.notes.append(f"STALE figure (>7 days old): {s} — "
                              "labelled, verify before quoting")

    # ---------- finalize ----------

    def finalize(self, state):
        # APRs from DefiLlama yields (largest-TVL pool per
        # project+symbol) — the lister itself only knows HLP (from
        # vaultDetails) and Storm SLP (from the Storm API).
        ymap = {}
        for p in self.yields():
            proj = (p.get("project") or "").lower()
            sym = (p.get("symbol") or "").upper()
            apy = p.get("apy")
            if apy is None:
                continue
            tvl = p.get("tvlUsd") or 0
            k = (proj, sym)
            if k not in ymap or tvl > ymap[k][0]:
                ymap[k] = (tvl, apy)
        APR_MAP = {
            "syrupUSDC": [("maple", "USDC")],
            "sUSDe": [("ethena-usde", "SUSDE"), ("ethena", "SUSDE"),
                      ("ethena", "USDE")],
            "fUSDT": [("fluid-lending", "USDT")],
            "stETH": [("lido", "STETH")],
            "cUSDC": [("save", "USDC")],
        }
        self.crosscheck_lending_tvl(ymap)
        # Merge duplicate rows: same wallet + chain + protocol + asset
        # (e.g. the two cUSDC entries of one Solend obligation, the two
        # Merkl USDC claim rows on Base).
        if ymap:
            self.note_source("DeFiLlama yields APR")
        merged = {}
        for r in self.rows:
            k = (r["wallet"], r["chain"], r["protocol"], r["asset"])
            if k in merged:
                m = merged[k]
                if m["usd"] is not None and r["usd"] is not None:
                    m["usd"] += r["usd"]
                elif r["usd"] is not None:
                    m["usd"] = r["usd"]
                if m["balance"] is not None and r["balance"] is not None:
                    m["balance"] += r["balance"]
                if m["apr"] is None:
                    m["apr"] = r["apr"]
                m["ctx"].update({kk: vv for kk, vv in r["ctx"].items()
                                if vv is not None and m["ctx"].get(kk) is None})
                if r["risk"]:
                    m["risk"] = (m["risk"] + "; " + r["risk"]) if m["risk"] else r["risk"]
            else:
                merged[k] = r
        self.rows = list(merged.values())
        for r in self.rows:
            if r["apr"] is None and r["asset"] in APR_MAP:
                for k in APR_MAP[r["asset"]]:
                    if k in ymap:
                        r["apr"] = ymap[k][1]
                        break
            inv, usd_inv, date = self.invested_for(r)
            r["invested"] = inv
            r["invested_usd"] = usd_inv
            r["deposited"] = date
            r["risk"] = self.compute_risk(r, state)
        self.rows.sort(key=lambda x: (x["usd"] is None,
                                      -(x["usd"] or 0)))
        self.validate()

    # ---------- print ----------

    def print_table(self, labels):
        def wl(w):
            return labels.get(w) or (w[:6] + "…" + w[-4:])
        print("Wallet | Asset | Protocol/app | APY | Total invested | "
              "Current Value | Date deposited | Possible risks")
        print("--- | --- | --- | --- | --- | --- | --- | ---")
        for r in self.rows:
            app = f"{r['protocol']} — {r['pool']}"
            print(f"{wl(r['wallet'])} | {r['asset']} | {app} | "
                  f"{fmt_apr(r['apr'])} | {r['invested']} | "
                  f"{fmt_usd(r['usd'])} | {r['deposited']} | {r['risk']}")
        total = sum(r["usd"] for r in self.rows if r["usd"] is not None)
        nd = sum(1 for r in self.rows if r["usd"] is None)
        inv_total = sum(r["invested_usd"] for r in self.rows
                        if r["invested_usd"] is not None)
        print(f"\nTOTAL (priced): ${total:,.2f} across {len(self.rows)} rows; "
              f"{nd} rows n/d (unpriced)")
        print(f"TOTAL INVESTED (USD-known rows only, mixed methods — see "
              f"per-row notes): ${inv_total:,.2f}")
        print(f"\nGenerated {datetime.now(timezone.utc).isoformat()[:19]}Z")
        if self.notes:
            print("\nNOTES:")
            for n in self.notes:
                print(" -", n)
        if self.D.notes:
            print("\nDEPOSIT NOTES:")
            for n in self.D.notes:
                print(" -", n)
        print("\nGAPS (what this table cannot show):")
        for g in GAPS:
            print(" -", g)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--evm", action="append", default=[])
    p.add_argument("--ton", action="append", default=[])
    p.add_argument("--sol", action="append", default=[])
    p.add_argument("--label", action="append", default=[],
                   help="ADDR:LABEL, e.g. 0x5c1b…:L1 (repeatable)")
    p.add_argument("--state", default="~/.cache/crypto-portfolio-sentry/state.json",
                   help="watch.py state file (risk baselines)")
    p.add_argument("--deposit-cache",
                   default="~/.cache/crypto-portfolio-sentry/deposits.json",
                   help="invested-method cache (7-day TTL)")
    p.add_argument("--refresh-deposits", action="store_true",
                   help="ignore the deposit cache and re-read tx history")
    args = p.parse_args()
    labels = {}
    for lb in args.label:
        if ":" in lb:
            a, l = lb.rsplit(":", 1)
            labels[a] = l
    state = {}
    try:
        with open(os.path.expanduser(args.state)) as f:
            state = json.load(f)
    except Exception:
        pass
    D = Deposits(args.deposit_cache, refresh=args.refresh_deposits)
    L = Lister(args, D)
    for w in args.evm:
        L.check_evm(w)
        L.check_morpho(w)
        L.check_hyperliquid(w)
        L.check_merkl(w)
    for w in args.ton:
        L.check_ton(w)
    for w in args.sol:
        L.check_sol(w)
    L.finalize(state)
    L.print_table(labels)
    D.save()


if __name__ == "__main__":
    main()
