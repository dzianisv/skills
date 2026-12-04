#!/usr/bin/env python3
"""Position Sentry — unified position lister (common listing logic).

One lister for every wallet, every chain: positions, pools, what is
inside each, how much yield it gives, and what risks each carries.
Replaces the ad-hoc per-chain reads (DeBank for EVM, TonAPI for TON,
Solana RPC for SOL) with a single script whose output is one table:

    wallet | chain | protocol | pool | asset | balance | usd | apr% | class | risk

Addresses come from the command line only — never hardcoded, never
committed with balances:

    python3 positions.py --evm 0x... --evm 0x... --ton UQ... --sol ...

How each chain is listed (all keyless, stdlib only):

EVM — two layers. (1) eth_call balanceOf over a registry of verified
contracts (publicnode RPCs: ethereum/base/optimism). (2) Rabby token
list (api.rabby.io/v1/user/token_list) as discovery for anything the
registry misses — best effort: Rabby rate-limits this VM often, so a
failure is non-fatal and the registry still covers the majors. On top:
Morpho vault + market positions (GraphQL userByAddress), Hyperliquid
spot / perps / vaults (info API), Merkl claimable rewards.
TON — TonAPI account + jettons; Storm vaults API for SLP rates/APR.
Solana — getTokenAccountsByOwner on BOTH token programs (SPL
TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA AND Token-2022
TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb — querying only SPL
once hid fragSOL and faked a "sold" claim); Solend obligations via
getProgramAccounts (memcmp offset 42 = wallet). An obligation holds
up to 10 deposit entries, stride 88 bytes from the first reserve at
offset 204 (amount = u64 LE at reserve+32) — the July Sheet and the
Dec 4 audit both read only entry 0 and missed the rest (a second
USDC deposit, a SOL deposit, a second USDC obligation and a USDS
obligation). Each entry's reserve is identified by its liquidity
mint (bytes 42..74 of the reserve account): USDC
EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v, SOL
So11111111111111111111111111111111111111112, USDS
USDSwr9ApdHk5bvJKMjzff41FfuX8bSxdKcR81vTwcA. USDC entries price at
the July-implied rate 1.302 (floor — rates only rise); SOL/USDS
entries at rate 1.0 (floor, unverified).

Cleanup rules (from defi-accountant): drop zero-balance positions;
SOL token balance > 0, native SOL > 0.001, TON jettons > 0.001,
Solend shares == 0 skipped, spam/blacklist tokens ignored.

Yield column: current APR only where a protocol exposes it keyless
(HLP from vaultDetails; Maple/sUSDe/Fluid/stETH/Save from DefiLlama
yields; Storm SLP from the Storm vaults API). Never invent a rate:
unknown prints n/d with the source. Morpho vault APY is n/d
(GraphQL netApy returns 0, REST has no APY field).

Risk column: classification + the watchlist check that covers the
position — it wires the lister output to the watchlist, it does not
duplicate alert logic. Classes follow the owner's stablecoin
keep-list (Dec 4, 2026): KEEP = USDC, USDT, eUSD only. SYNTHETIC =
any stablecoin-pegged receipt/yield token that is not one of those
(syrupUSDC, sUSDe, fUSDT, jUSDC, HLP shares, jlUSDS, exmUSDC, USDR).
OTHER = everything else (not a stablecoin — out of keep-list scope).
NOTE on eUSD: the owner's eUSD is Reserve Protocol "Electronic
Dollar" (Base 0xCfA3Ef56d303AE4fAabA0592388F19d7C3399FB4) — a basket
of yield-bearing USDC/USDT derivatives (~65% USDC / 25% USDT / 10%
PYUSD). His belief (USDC+USDT inside) is CORRECT (verified Dec 4
by the audit subagent via Base RPC + Reserve docs). Lybra eUSD is a
DIFFERENT token (his balance 0) — never call his eUSD Lybra, and
never cite Lybra docs for it. Watch: the new basket carries 50%
Morpho exposure (Gauntlet vaults).

Known gaps (see SKILL.md "Unified listing" for the full list):
AsterDEX (in-app only, account privacy), Lighter (API returns
empty), jUSDC contract unresolved (DeBank only), Uniswap V3 NFT
position #451323 (needs NPM reads), Polygon POL staking, DeDust /
Coffee LP price (pool lookup ambiguous), fragSOL price (not on
DefiLlama), fUSDT USD (Fluid exchange rate has no keyless source),
Solend exchange rate (July-implied 1.302, unverified), DeBank is
EVM-only (never use it for SOL/TON), Jupiter price API returns
nothing from this VM, 1inch API is key-gated + HTML-blocked from
this VM (trade history: use Blockscout tokentx per chain instead).
"""

import argparse
import base64
import json
import sys
import time
import urllib.request

UA = {"User-Agent": "position-sentry/1.0"}

# --- verified contracts (Dec 4, 2026; see SKILL.md for provenance) ---
# (symbol, address, decimals, coingecko id or None)
EVM_RPC = {
    "ethereum": "https://ethereum.publicnode.com",
    "base": "https://base.publicnode.com",
    "optimism": "https://optimism.publicnode.com",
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
}
# prices with no reliable CoinGecko id: (asset, price, source).
# eUSD is CoinGecko 'electronic-usd' now; Merkl stays as fallback.
STATIC_PRICES = {
    "eUSD": (0.9984, "Merkl"),
}
# native chain symbols for eth_getBalance pricing
NATIVE_CG = {"ethereum": "ethereum", "base": "ethereum", "optimism": "ethereum"}

MORPHO_GRAPHQL = "https://api.morpho.org/graphql"
MORPHO_CHAINS = [1, 8453, 42161, 10, 137]
HYPERLIQUID_INFO = "https://api.hyperliquid.xyz/info"
MERKL_CHAINS = [1, 8453, 42161, 10, 137]
RABBY_URL = "https://api.rabby.io/v1/user/token_list?id={}&is_all=true"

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
# Solend cUSDC exchange rate: NOT verified live. July snapshot implied
# 1.302. defi-accountant's 1.287 is older still. Print the
# July-implied rate, labelled, never as live.
SOLEND_RATE_JULY = 1.302

COINGECKO_URL = (
    "https://api.coingecko.com/api/v3/simple/price"
    "?ids=usd-coin,tether,ethereum,lido-staked-ether,ethena-staked-usde,"
    "syrupusdc,morpho,coinbase-wrapped-staked-eth,optimism,hyperliquid,"
    "the-open-network,solana,electronic-usd,coinbase-wrapped-btc,linea,"
    "starknet,pax-gold,matic-network&vs_currencies=usd"
)
DEFILLAMA_COINS = "https://coins.llama.fi/prices/current/"
DEFILLAMA_YIELDS = "https://yields.llama.fi/pools"

KEEP = {"USDC", "USDT", "eUSD"}
SYNTHETIC = {"sUSDe", "syrupUSDC", "fUSDT", "jUSDC", "HLP", "USDR",
             "jlUSDS", "jlUSDC", "exmUSDC", "cUSDC", "cUSDS"}
# cUSDC/cUSDS are Solend receipt tokens — on the close list per the
# Dec 4 stablecoin audit (see SKILL.md). cSOL is a SOL deposit, not
# a stablecoin receipt, so it stays OTHER.
SPAM = {"1", "FAM", "PAP", "PORT", "ՍꓢⅮТ"}  # dust/poison tokens seen on B3

RISK = {
    "USDC": "peg check (watch.py)",
    "USDT": "peg check (watch.py)",
    "eUSD": "Reserve Protocol Electronic Dollar — basket of yield-bearing USDC/USDT derivatives (~65% USDC / 25% USDT / 10% PYUSD); new basket carries 50% Morpho exposure (Gauntlet vaults)",
    "syrupUSDC": "NAV check; Maple self-lending (Bitquery Nov 2026); withdrawal queue ~45h median; receipt token — on close list (not a hedge synthetic, user may carve out on review)",
    "sUSDe": "NAV check; delta-hedge synthetic — the only true trading/hedge synthetic (user definition)",
    "fUSDT": "Fluid Mar 2026 bad debt (repaired); DEX v1 paused Nov 26-29 (repaired); receipt token — on close list",
    "exmUSDC": "Morpho share-price check; utilization; vault APY n/d; receipt token — on close list",
    "jUSDC": "Veranta junior tranche; contract unresolved — DeBank only; on close list",
    "HLP": "equity -2%/day check; APR print only; counterparty risk; on close list",
    "stETH": "ratio check (<0.98 alert)",
    "cbETH": "LST; ratio check (Coinbase)",
    "cbBTC": "wrapped BTC (Coinbase)",
    "jlUSDS": "Jupiter Lend receipt; on close list",
    "cUSDC": "Solend receipt; on close list",
    "cUSDS": "Solend receipt; on close list",
    "cSOL": "Solend SOL deposit",
    "fragSOL": "fragmetric receipt; priced at SOL price (proxy — LST ~1 SOL; not on DefiLlama)",
    "USDT-SLP": "Storm vault; LP risk",
    "TON-SLP": "Storm vault; LP risk",
    "LP": "DeDust LP; price n/d (pool lookup ambiguous)",
    "GRAM/USDT LP": "Coffee LP; price n/d (pool lookup ambiguous)",
    "DeDust LP": "LP; price n/d (pool lookup ambiguous)",
    "Coffee LP": "LP; price n/d",
    "SOL": "-",
    "TON": "-",
    "HYPE": "-",
    "JUP": "-",
    "USOL": "HL spot; ~SOL",
    "MAX": "HL spot; price n/d",
    "UPUMP": "HL spot; price n/d",
    "MORPHO": "governance only",
    "OP": "governance; dust",
    "LINEA": "governance; dust",
    "STRK": "governance; dust",
    "PAXG": "gold-backed token",
    "POL": "governance; dust",
}

GAPS = [
    "AsterDEX — in-app only, account privacy blocks keyless reads",
    "Lighter — API returns empty; perps in-app only",
    "jUSDC (Veranta) — contract unresolved; DeBank only",
    "Uniswap V3 NFT #451323 — needs NPM reads; manual",
    "Polygon POL staking + USDR — contracts unresolved; manual",
    "CAKE / AERO / SEAM / EXTRA / PENDLE / GRAIL / LIT dust — contracts not in registry; Rabby returns [] from this VM",
    "DeDust / Coffee LP — price n/d (pool lookup ambiguous)",
    "fragSOL — priced at SOL price (proxy; not on DefiLlama; July-implied 1.124x SOL, unverified)",
    "fUSDT USD — n/d (Fluid exchange rate has no keyless source; Aug 19 redeem was 1.2015, stale)",
    "Morpho vault APY — n/d (GraphQL netApy 0, REST has no APY field)",
    "Solend exchange rates — USDC July-implied 1.302 (floor, rate only rises); SOL/USDS entries priced at rate 1.0 (floor, unverified); live rates not derivable from the reserve account with known offsets",
    "DeBank is EVM-only (never for SOL/TON); Jupiter price API empty from this VM",
    "1inch API is key-gated + HTML-blocked from this VM; trade history via Blockscout tokentx per chain",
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
    return get_json(url, {"jsonrpc": "2.0", "id": 1, "method": method,
                          "params": params}, timeout=timeout)["result"]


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


def classify(asset):
    if asset in KEEP:
        return "KEEP"
    if asset in SYNTHETIC:
        return "SYNTHETIC"
    return "OTHER"


def risk_for(asset, extra=""):
    r = RISK.get(asset, "-")
    return f"{r} {extra}".strip() if extra else r


class Lister:
    def __init__(self):
        self.rows = []       # dicts: wallet, chain, protocol, pool, asset, balance, usd, apr, class, risk
        self.notes = []      # non-fatal source problems, printed at the end
        self.prices = {}     # coingecko id -> usd
        self.dl_prices = {}  # "solana:<mint>" -> usd
        self.yields = {}     # (project, symbol) -> apy, largest-TVL match

    def add(self, wallet, chain, protocol, pool, asset, balance, usd, apr=None, extra=""):
        # drop sub-$0.01 dust rows (a $0.00 USDT speck is noise, not a position)
        if usd is not None and 0 <= usd < 0.01:
            return
        self.rows.append({
            "wallet": wallet, "chain": chain, "protocol": protocol,
            "pool": pool, "asset": asset, "balance": balance, "usd": usd,
            "apr": apr, "class": classify(asset),
            "risk": risk_for(asset, extra),
        })

    def price_cg(self, cid):
        try:
            return float(self.prices[cid]["usd"])
        except (KeyError, TypeError, ValueError):
            return None

    def load_prices(self):
        try:
            self.prices = get_json(COINGECKO_URL)
        except Exception as e:
            self.notes.append(f"CoinGecko failed: {e} (prices n/d)")
            self.prices = {}
        # DeFiLlama fallback when CoinGecko drops an id (it dropped
        # lido-staked-ether on Dec 4, leaving stETH USD n/d). Same
        # fallback watch.py uses for the stETH/ETH ratio.
        missing = [cid for cid in ("lido-staked-ether", "ethereum")
                   if cid not in self.prices]
        if missing:
            contracts = {
                "lido-staked-ether": "ethereum:0xae7ab96520DE3A18E5e111B5EaAb095312D7fE84",
                "ethereum": "ethereum:0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2",
            }
            try:
                keys = ",".join(contracts[c] for c in missing)
                dl = get_json(DEFILLAMA_COINS + keys, timeout=20)["coins"]
                for cid in missing:
                    p = dl.get(contracts[cid], {}).get("price")
                    if p:
                        self.prices[cid] = {"usd": p}
            except Exception as e:
                self.notes.append(f"DeFiLlama price fallback failed: {e}")
        # static prices are a fallback for the token loop, not a
        # CoinGecko id — see check_evm (CoinGecko first, then static).

    def load_yields(self):
        """DefiLlama yields, largest-TVL pool per (project, symbol)."""
        try:
            d = get_json(DEFILLAMA_YIELDS, timeout=30)
        except Exception as e:
            self.notes.append(f"DefiLlama yields failed: {e} (APRs n/d)")
            return
        best = {}
        for p in d.get("data", []):
            key = ((p.get("project") or "").lower(), (p.get("symbol") or "").upper())
            tvl = p.get("tvlUsd") or 0
            if key not in best or tvl > best[key][0]:
                best[key] = (tvl, p.get("apy"))
        for (proj, sym), (_tvl, apy) in best.items():
            self.yields[(proj, sym)] = apy

    def yield_for(self, project, symbol):
        a = self.yields.get((project.lower(), symbol.upper()))
        return a if a is not None else None


    # ---------------- EVM ----------------

    def evm_balance_of(self, chain, token_addr, wallet):
        """balanceOf via eth_call on the chain's publicnode RPC."""
        data = "0x70a08231" + wallet[2:].lower().zfill(64)
        res = rpc(EVM_RPC[chain], "eth_call",
                  [{"to": token_addr, "data": data}, "latest"])
        return int(res, 16)

    def evm_native(self, chain, wallet):
        res = rpc(EVM_RPC[chain], "eth_getBalance", [wallet, "latest"])
        return int(res, 16) / 1e18

    def check_evm(self, wallet):
        seen = set()  # (chain, contract lower) already listed via registry
        for chain, tokens in EVM_TOKENS.items():
            # native balance (dust: keep only if > $1)
            try:
                eth = self.evm_native(chain, wallet)
                p = self.price_cg(NATIVE_CG[chain])
                if eth > 0 and p and eth * p > 1:
                    self.add(wallet, chain, "wallet", "native", "ETH",
                             eth, eth * p)
            except Exception as e:
                self.notes.append(f"{chain} native balance for {wallet[:10]}… failed: {e}")
            for sym, addr, dec, cg in tokens:
                try:
                    raw = self.evm_balance_of(chain, addr, wallet)
                except Exception as e:
                    self.notes.append(f"{chain} {sym} balanceOf failed: {e}")
                    continue
                seen.add((chain, addr.lower()))
                bal = raw / 10 ** dec
                if bal == 0:
                    continue
                if sym in SPAM:
                    continue
                price = self.price_cg(cg) if cg else None
                if price is None and sym in STATIC_PRICES:
                    price = STATIC_PRICES[sym][0]  # Merkl fallback
                usd = bal * price if price is not None else None
                apr = None
                extra = ""
                if sym == "syrupUSDC":
                    apr = self.yield_for("maple", "USDC")
                elif sym == "sUSDe":
                    apr = self.yield_for("ethena-usde", "SUSDE")
                elif sym == "fUSDT":
                    apr = self.yield_for("fluid-lending", "USDT")
                    extra = "(Aug 19 redeem 1.2015 USDT/fUSDT, stale)"
                elif sym == "stETH":
                    apr = self.yield_for("lido", "STETH")
                elif sym == "eUSD":
                    if self.price_cg(cg) is None:
                        extra = "(price: Merkl 0.9984 fallback)"
                self.add(wallet, chain, "wallet", "token", sym, bal, usd, apr, extra)
        # Rabby discovery for anything the registry misses (best effort)
        self.check_rabby(wallet, seen)
        # Morpho positions
        self.check_morpho(wallet)
        # Hyperliquid spot / perps / vaults
        self.check_hyperliquid(wallet)
        # Merkl claimable rewards
        self.check_merkl(wallet)

    def check_rabby(self, wallet, seen):
        for attempt in range(3):
            try:
                d = get_json(RABBY_URL.format(wallet), timeout=20)
                break
            except Exception as e:
                if attempt == 2:
                    self.notes.append(f"Rabby token list for {wallet[:10]}… failed (rate-limited?): {e} — registry covers majors")
                    return
                time.sleep(5 * (attempt + 1))
        items = d if isinstance(d, list) else d.get("tokens") or d.get("result") or []
        for t in items:
            try:
                chain = (t.get("chain") or "").lower()
                addr = (t.get("id") or "").lower()
                if not addr or (chain, addr) in seen:
                    continue
                sym = t.get("symbol") or t.get("name") or addr[:8]
                if sym in SPAM:
                    continue
                amt = float(t.get("amount") or 0)
                price = t.get("price")
                usd = amt * price if price else None
                if usd is None or usd < 1:
                    continue
                self.add(wallet, chain or "?", "wallet", "token (rabby)",
                         sym, amt, usd)
            except Exception:
                continue

    def check_morpho(self, wallet):
        q = (
            'query { userByAddress(address: "%s", chainId: %d) { '
            'vaultPositions { vault { address symbol } '
            'state { shares assets assetsUsd } } '
            'marketPositions { market { lltv loanAsset { symbol } '
            'collateralAsset { symbol } } healthFactor '
            'state { supplyAssets borrowAssets collateral } } } }'
        )
        for chain_id in MORPHO_CHAINS:
            try:
                d = get_json(MORPHO_GRAPHQL, {"query": q % (wallet, chain_id)})
                u = (d.get("data") or {}).get("userByAddress") or {}
            except Exception as e:
                self.notes.append(f"Morpho GraphQL chain {chain_id} failed: {e}")
                continue
            for vp in u.get("vaultPositions") or []:
                st = vp.get("state") or {}
                shares = float(st.get("shares") or 0)
                if shares == 0:
                    continue
                v = vp.get("vault") or {}
                sym = v.get("symbol") or "vault"
                assets_usd = st.get("assetsUsd")
                usd = float(assets_usd) if assets_usd is not None else None
                if usd is None and st.get("assets") is not None:
                    usd = float(st["assets"]) / 1e6  # USDC vaults
                chain = {1: "ethereum", 8453: "base", 42161: "arbitrum",
                         10: "optimism", 137: "polygon"}.get(chain_id, str(chain_id))
                self.add(wallet, chain, "Morpho", "vault " + (v.get("address") or "")[:10],
                         sym, shares / 1e18, usd, None,
                         "(share price via watch.py; APY n/d)")
            for mp in u.get("marketPositions") or []:
                st = mp.get("state") or {}
                borrow = float(st.get("borrowAssets") or 0)
                supply = float(st.get("supplyAssets") or 0)
                if borrow == 0 and supply == 0:
                    continue
                m = mp.get("market") or {}
                loan = (m.get("loanAsset") or {}).get("symbol") or "?"
                coll = (m.get("collateralAsset") or {}).get("symbol") or "?"
                hf = mp.get("healthFactor")
                chain = {1: "ethereum", 8453: "base", 42161: "arbitrum",
                         10: "optimism", 137: "polygon"}.get(chain_id, str(chain_id))
                if borrow > 0:
                    self.add(wallet, chain, "Morpho", f"borrow {loan}/{coll}",
                             loan, -borrow / 1e6, -borrow / 1e6, None,
                             f"(BORROW — healthFactor {hf})")
                if supply > 0:
                    self.add(wallet, chain, "Morpho", f"supply {loan}/{coll}",
                             loan, supply / 1e6, supply / 1e6)

    def check_hyperliquid(self, wallet):
        try:
            spot = get_json(HYPERLIQUID_INFO,
                            {"type": "spotClearinghouseState", "user": wallet})
        except Exception as e:
            self.notes.append(f"Hyperliquid spot for {wallet[:10]}… failed: {e}")
            spot = None
        if spot:
            for b in spot.get("balances") or []:
                coin = b.get("coin")
                total = float(b.get("total") or 0)
                if total == 0 or coin in SPAM:
                    continue
                price = None
                if coin == "USDC":
                    price = 1.0
                elif coin == "HYPE":
                    price = self.price_cg("hyperliquid")
                elif coin == "USOL":
                    price = self.price_cg("solana")
                usd = total * price if price is not None else None
                self.add(wallet, "hyperliquid", "Hyperliquid", "spot",
                         coin, total, usd)
        try:
            cl = get_json(HYPERLIQUID_INFO,
                          {"type": "clearinghouseState", "user": wallet})
        except Exception as e:
            self.notes.append(f"Hyperliquid perps for {wallet[:10]}… failed: {e}")
            cl = None
        if cl:
            # free USDC sitting in the perps account (July Sheet row
            # "Perps Withdrawable") — distinct from the perp margins
            # above, which are committed capital.
            wd = float(cl.get("withdrawable") or 0)
            if wd > 0:
                self.add(wallet, "hyperliquid", "Hyperliquid", "perps",
                         "USDC", wd, wd, None, "(withdrawable balance)")
            for ap in cl.get("assetPositions") or []:
                pos = (ap.get("position") or {})
                coin = pos.get("coin")
                szi = float(pos.get("szi") or 0)
                if szi == 0:
                    continue
                margin = float(pos.get("marginUsed") or 0)
                upl = float(pos.get("unrealizedPnl") or 0)
                lev = (pos.get("leverage") or {}).get("value")
                liq = pos.get("liquidationPx")
                liq_s = f"${liq}" if liq else "n/d"
                self.add(wallet, "hyperliquid", "Hyperliquid", "perp",
                         coin + "/PERP", szi, margin + upl, None,
                         f"(LEVERAGED LONG {lev}x — liquidation {liq_s}; "
                         f"P&L ${upl:+,.2f})")
        try:
            eqs = get_json(HYPERLIQUID_INFO,
                           {"type": "userVaultEquities", "user": wallet})
        except Exception as e:
            self.notes.append(f"Hyperliquid vaults for {wallet[:10]}… failed: {e}")
            eqs = None
        for v in eqs or []:
            equity = float(v.get("equity") or 0)
            if equity == 0:
                continue
            vault = v.get("vaultAddress")
            apr = None
            name = vault
            try:
                det = get_json(HYPERLIQUID_INFO,
                               {"type": "vaultDetails", "vaultAddress": vault})
                apr = float(det.get("apr") or 0) * 100
                name = det.get("name") or vault
            except Exception as e:
                self.notes.append(f"HLP vaultDetails {vault} failed: {e}")
            self.add(wallet, "hyperliquid", "Hyperliquid", f"vault {name}",
                     "HLP", equity, equity, apr)

    def check_merkl(self, wallet):
        for chain_id in MERKL_CHAINS:
            try:
                d = get_json(
                    f"https://api.merkl.xyz/v4/users/{wallet}/rewards"
                    f"?chainId={chain_id}", timeout=20)
            except Exception:
                continue
            items = d if isinstance(d, list) else []
            for entry in items:
                for r in entry.get("rewards") or []:
                    tok = r.get("token") or {}
                    amt = float(r.get("amount") or 0) / 10 ** int(tok.get("decimals") or 18)
                    if amt == 0:
                        continue
                    price = tok.get("price")
                    usd = amt * float(price) if price else None
                    sym = tok.get("symbol") or "?"
                    if sym in SPAM:
                        continue
                    chain = {1: "ethereum", 8453: "base", 42161: "arbitrum",
                             10: "optimism", 137: "polygon"}.get(chain_id, str(chain_id))
                    self.add(wallet, chain, "Merkl", "claimable rewards",
                             sym, amt, usd)


    # ---------------- TON ----------------

    def check_ton(self, wallet):
        try:
            acc = get_json(f"{TONAPI}/accounts/{wallet}")
            ton = float(acc.get("balance") or 0) / 1e9
        except Exception as e:
            self.notes.append(f"TonAPI account {wallet[:10]}… failed: {e}")
            return
        ton_price = self.price_cg("the-open-network")
        if ton > 0:
            self.add(wallet, "ton", "wallet", "native", "TON", ton,
                     ton * ton_price if ton_price else None)
        try:
            jets = get_json(f"{TONAPI}/accounts/{wallet}/jettons").get("balances", [])
        except Exception as e:
            self.notes.append(f"TonAPI jettons {wallet[:10]}… failed: {e}")
            return
        # Storm vaults: rate + APR per LP jetton master
        storm = {}
        try:
            vaults = get_json(STORM_VAULTS, timeout=20)
            if isinstance(vaults, dict):
                vaults = vaults.get("vaults") or vaults.get("data") or []
            for v in vaults or []:
                master = ((v.get("config") or {}).get("lpJettonMaster") or "").lower()
                rate = v.get("rate")
                apr = (v.get("apr") or {}).get("year")
                name = (v.get("config") or {}).get("asset", {}).get("name")
                if master and rate is not None:
                    storm[master] = (float(rate) / 1e9,
                                     float(apr) if apr is not None else None,
                                     name)
        except Exception as e:
            self.notes.append(f"Storm vaults API failed: {e} (SLP USD/APR n/d)")
        usdt_price = self.price_cg("tether") or 1.0
        for b in jets:
            jet = b.get("jetton") or {}
            if jet.get("verification") == "blacklist":
                continue
            dec = int(jet.get("decimals") or 0)
            amt = int(b.get("balance") or 0) / 10 ** dec
            if amt <= 0.001:
                continue
            sym = jet.get("symbol") or "?"
            if sym == "USD₮":
                sym = "USDT"  # TonAPI spells it with ₮; it is USDT (KEEP)
            if sym in SPAM:
                continue
            master = (jet.get("address") or "").lower()
            usd = None
            apr = None
            extra = ""
            if master in storm:
                rate, apr, _name = storm[master]
                underlying = amt * rate
                if sym in ("USDT-SLP", "USD₮-SLP") or "USDT" in sym.upper():
                    usd = underlying * usdt_price
                elif "TON" in sym.upper():
                    usd = underlying * ton_price if ton_price else None
                extra = f"(Storm rate {rate:.4f}, APR {apr}%)" if apr is not None else f"(Storm rate {rate:.4f})"
            elif sym in ("USD₮", "USDT"):
                usd = amt * usdt_price
            # DeDust / Coffee LP and YT/PT: no keyless price — n/d
            self.add(wallet, "ton", "TON DeFi", "jetton", sym, amt, usd, apr, extra)

    # ---------------- Solana ----------------

    def check_sol(self, wallet):
        try:
            bal = sol_rpc("getBalance", [wallet])["value"] / 1e9
        except Exception as e:
            self.notes.append(f"Solana getBalance {wallet[:10]}… failed: {e}")
            return
        sol_price = self.price_cg("solana")
        if bal > 0.001:
            self.add(wallet, "solana", "wallet", "native", "SOL", bal,
                     bal * sol_price if sol_price else None)
        # both token programs — SPL-only once hid fragSOL (Token-2022)
        mints = {}
        for prog in (SOL_PROGRAM_SPL, SOL_PROGRAM_2022):
            try:
                accts = sol_rpc("getTokenAccountsByOwner",
                            [wallet, {"programId": prog},
                             {"encoding": "jsonParsed"}])["value"]
            except Exception as e:
                self.notes.append(f"Solana token accounts ({prog[:8]}…) failed: {e}")
                continue
            for a in accts:
                info = a["account"]["data"]["parsed"]["info"]
                amt = info["tokenAmount"]["uiAmount"]
                if not amt:
                    continue
                mint = info["mint"]
                mints[mint] = mints.get(mint, 0) + amt
        if mints:
            try:
                keys = ",".join("solana:" + m for m in mints)
                dl = get_json(DEFILLAMA_COINS + keys, timeout=20)["coins"]
                self.dl_prices.update({k: v["price"] for k, v in dl.items()})
            except Exception as e:
                self.notes.append(f"DefiLlama coins failed: {e} (SPL USD n/d)")
        known = {JUP_MINT: "JUP", USDC_MINT_SOL: "USDC",
                 JLUSDS_MINT: "jlUSDS", FRAGSOL_MINT: "fragSOL",
                 SOL_MINT: "wSOL"}
        for mint, amt in sorted(mints.items()):
            sym = known.get(mint, mint[:8] + "…")
            if sym in SPAM:
                continue
            price = self.dl_prices.get("solana:" + mint)
            if price is None and sym == "fragSOL":
                price = sol_price  # proxy: LST ~1 SOL (not on DefiLlama)
            usd = amt * price if price is not None else None
            extra = ""
            if sym == "fragSOL":
                extra = "(priced at SOL price, proxy)"
            self.add(wallet, "solana", "Solana", "token", sym, amt, usd, None, extra)
        # Solend obligations (Save): up to 10 deposit entries, stride
        # 88 bytes from the first reserve at offset 204 (amount = u64
        # LE at reserve+32). The July Sheet read only entry 0 and
        # missed a second USDC deposit, a SOL deposit, a second
        # obligation (USDS) and SOL.2's USDC deposit — read them all.
        # Each entry's reserve is identified by its liquidity mint
        # (bytes 42..74 of the reserve account).
        try:
            accts = sol_rpc("getProgramAccounts",
                        [SOLEND_PROGRAM,
                         {"encoding": "base64",
                          "filters": [{"memcmp": {"offset": 42, "bytes": wallet}}]}],
                        timeout=30)
        except Exception as e:
            self.notes.append(f"Solend getProgramAccounts failed: {e}")
            accts = []
        for a in accts:
            raw = base64.b64decode(a["account"]["data"][0])
            for i in range(10):
                res_off, amt_off = 204 + 88 * i, 236 + 88 * i
                if len(raw) < amt_off + 8:
                    break
                shares = int.from_bytes(raw[amt_off:amt_off + 8], "little")
                if shares == 0:
                    continue
                reserve = b58encode(raw[res_off:res_off + 32])
                asset, dec, csym, rate, rate_note = self.solend_reserve(reserve)
                units = shares / 10 ** dec
                if asset == "SOL":
                    sol_p = self.price_cg("solana")
                    usd = units * rate * sol_p if sol_p else None
                elif asset in ("USDC", "USDS"):
                    usd = units * rate
                else:
                    usd = None
                apr = self.yield_for("save", asset)
                self.add(wallet, "solana", "Solend", f"lending {asset}",
                         csym, shares, usd, apr,
                         f"(shares {shares:,}; rate {rate_note})")

    def solend_reserve(self, reserve):
        """(asset, decimals, cToken symbol, rate, rate note) for a
        Solend reserve address. Identifies the asset by the reserve
        account's liquidity mint (bytes 42..74). Cached per run."""
        if not hasattr(self, "_reserve_cache"):
            self._reserve_cache = {}
        if reserve in self._reserve_cache:
            return self._reserve_cache[reserve]
        result = ("?", 6, "c?", None, "(reserve unreadable)")
        try:
            info = sol_rpc("getAccountInfo",
                           [reserve, {"encoding": "base64"}])["value"]
            raw = base64.b64decode(info["data"][0])
            mint = b58encode(raw[42:74])
        except Exception as e:
            self.notes.append(f"Solend reserve {reserve[:8]}… unreadable: {e}")
            self._reserve_cache[reserve] = result
            return result
        known = {
            USDC_MINT_SOL: ("USDC", 6, "cUSDC", SOLEND_RATE_JULY,
                            f"July-implied {SOLEND_RATE_JULY}, unverified (floor)"),
            SOL_MINT: ("SOL", 9, "cSOL", 1.0, "1.0 assumed (floor, unverified)"),
            "USDSwr9ApdHk5bvJKMjzff41FfuX8bSxdKcR81vTwcA": (
                "USDS", 6, "cUSDS", 1.0, "1.0 assumed (floor, unverified)"),
            "Es9vMFrzaCERmJfrF4H2FYD4KCoNkY11McCe8BenwNYB": (
                "USDT", 6, "cUSDT", 1.0, "1.0 assumed (floor, unverified)"),
        }
        result = known.get(mint, ("?" + mint[:8], 6, "c?", None, "(unknown reserve)"))
        self._reserve_cache[reserve] = result
        return result


def b58encode(b):
    """Base58 encode bytes (stdlib only — no base58 module)."""
    alphabet = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"
    n = int.from_bytes(b, "big")
    s = ""
    while n:
        n, r = divmod(n, 58)
        s = alphabet[r] + s
    return "1" * (len(b) - len(b.lstrip(b"\x00"))) + s


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--evm", action="append", default=[], metavar="ADDR")
    ap.add_argument("--ton", action="append", default=[], metavar="ADDR")
    ap.add_argument("--sol", action="append", default=[], metavar="ADDR")
    args = ap.parse_args()
    if not (args.evm or args.ton or args.sol):
        ap.error("pass at least one --evm, --ton or --sol address")
    L = Lister()
    L.load_prices()
    L.load_yields()
    for w in args.evm:
        L.check_evm(w)
    for w in args.ton:
        L.check_ton(w)
    for w in args.sol:
        L.check_sol(w)

    print("| wallet | chain | protocol | pool | asset | balance | usd | apr% | class | risk |")
    print("|---|---|---|---|---|---:|---:|---:|---|---|---|")
    total = 0.0
    nd = 0
    for r in L.rows:
        if r["usd"] is not None:
            total += r["usd"]
        else:
            nd += 1
        print(f"| {r['wallet'][:10]}… | {r['chain']} | {r['protocol']} | "
              f"{r['pool']} | {r['asset']} | {fmt_bal(r['balance'])} | "
              f"{fmt_usd(r['usd'])} | {fmt_apr(r['apr'])} | {r['class']} | "
              f"{r['risk']} |")
    print()
    print(f"TOTAL (priced rows only): ${total:,.2f} across {len(L.rows)} rows; "
          f"{nd} rows n/d (see gaps).")
    if L.notes:
        print()
        print("NOTES:")
        for n in L.notes:
            print(f"  - {n}")
    print()
    print("KNOWN GAPS (unscriptable — see SKILL.md):")
    for g in GAPS:
        print(f"  - {g}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
