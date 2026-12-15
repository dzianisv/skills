#!/usr/bin/env python3
"""History audit — realized DeFi yield from a wallet-boundary ledger.

Stage 1 builds a transfer ledger. History is paginated. A full page is
never treated as the whole history. Blockscout v2, Blockscout v1, and
Rabby's public history API are tried; the source with the most
transactions wins. A 403, a repeated page, or a stuck cursor is a
failure, not an empty wallet.

Stage 2 attributes positions and checks the conservation anchor.

    anchor = idle stables + open yield-position value + capital_out - capital_in

Inter-wallet transfers inside the owned set net to zero (cluster mode).
A stable that moves vault → wallet → vault never crosses that boundary,
so a rotation does not look like a loss. Values are never invented:
unpriced amounts stay unknown and are listed as gaps.

Protocol names come from scripts/protocol_registry.json (contract
address → protocol). Token-symbol substrings are not a label.

api.debank.com is not called. Rabby history is transfer history only.
Receipt-token NAVs are not taken from Rabby/DeBank prices.

Usage:
    python3 history_audit.py --ledger ledger.json --now 1733702400 --out audit.csv
    python3 history_audit.py --fetch --evm 0x... --ton UQ... --sol ... --label 0x...:L1 --now <unix> --out audit.csv
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, field, fields
from datetime import datetime, timezone
from pathlib import Path

USER_AGENT = "crypto-portfolio-sentry/1.0"
DEFAULT_PAGE_SIZE = 100
DUST = 1e-6
ANCHOR_TOLERANCE = 0.01

# Spam is a URL, a domain, or a homoglyph — not the words "reward",
# "claim", or "redeem", which are ordinary DeFi vocabulary.
SPAM_RE = re.compile(
    r"(https?://|t\.me/|\.com\b|\.xyz\b|claim\s+at\b|visit\s+https?://|[Ѐ-ӿ])",
    re.I,
)

REAL_FALLBACK = (
    "re.al (LayerZero chain 237) halted in July 2025 and has no keyless "
    "history indexer. A send to the LayerZero endpoint is recorded on the "
    "source chain and left unverified on the destination. Do not invent "
    "a redeemed balance."
)

# Merkl Distributor, same address on the EVM chains this audit covers.
# https://developers.merkl.xyz/resources/chains-and-contracts
MERKL_DISTRIBUTOR = "0x3ef3d8ba38ebe18db133cec108f4d14ce00dd9ae"

# reason → the vault the compensation belongs to. Same map as positions.py
# MERKL_COMPENSATION_LINKS. A payout is income of that position, not a
# zeroed unidentified inflow and not a standalone profit.
COMPENSATION_LINKS = {
    "resolv-compensation": {
        "chain": "base",
        "vault": "0x23479229e52ab6aad312d0b03df9f33b46753b5e",
        "incident": "Resolv USR loss",
    },
}

EVM_CHAINS = {
    "ethereum": {"blockscout": "https://eth.blockscout.com", "rabby": "eth"},
    "base": {"blockscout": "https://base.blockscout.com", "rabby": "base"},
    "arbitrum": {"blockscout": "https://arbitrum.blockscout.com", "rabby": "arb"},
    "optimism": {"blockscout": "https://optimism.blockscout.com", "rabby": "op"},
    "polygon": {"blockscout": "https://polygon.blockscout.com", "rabby": "matic"},
    "avalanche": {"blockscout": "https://avalanche.blockscout.com", "rabby": "avax"},
}

RABBY_CHAIN_NAMES = {
    "ethereum": {"eth", "ethereum"},
    "base": {"base"},
    "arbitrum": {"arb", "arbitrum"},
    "optimism": {"op", "optimism"},
    "polygon": {"matic", "polygon"},
    "avalanche": {"avax", "avalanche"},
}

CHAIN_IDS = {
    "ethereum": 1,
    "base": 8453,
    "arbitrum": 42161,
    "optimism": 10,
    "polygon": 137,
    "avalanche": 43114,
}
ID_TO_CHAIN = {v: k for k, v in CHAIN_IDS.items()}

# Address → (symbol, decimals). Face value $1. Symbol lookalikes that
# are not in this map are not treated as stables.
STABLES = {
    "0xa0b86991c6218b36c1d19d4a2e9eb0ce3606eb48": ("USDC", 6),
    "0xdac17f958d2ee523a2206206994597c13d831ec7": ("USDT", 6),
    "0x6b175474e89094c44da98b954eedeac495271d0f": ("DAI", 18),
    "0x4c9edd5852cd905f086c759e8383e09bff1e68b3": ("USDe", 18),
    "0x833589fcd6edb6e08f4c7c32d4f71b54bda02913": ("USDC", 6),
    "0xd9aaec86b65d86f6a7b5b1b0c42ffa531710b6ca": ("USDbC", 6),
    "0x50c5725949a6f0c72e6c4a641f24049a917db0cb": ("DAI", 18),
    "0xcfa3ef56d303ae4faaba0592388f19d7c3399fb4": ("eUSD", 18),
    "0xaf88d065e77c8cc2239327c5edb3a432268e5831": ("USDC", 6),
    "0xff970a61a04b1ca14834a43f5de4533ebddb5cc8": ("USDC.e", 6),
    "0xfd086bc7cd5c481dcc9c85ebe478a1c0b69fcbb9": ("USDT", 6),
    "0xda10009cbd5d07dd0cecc66161fc93d7c9000da1": ("DAI", 18),
    "0x0b2c639c533813f4aa9d7837caf62653d097ff85": ("USDC", 6),
    "0x7f5c764cbc14f9669b88837ca1490cca17c31607": ("USDC.e", 6),
    "0x94b008aa00579c1307b0ef2c499ad98a8ce58e58": ("USDT", 6),
    "0x3c499c542cef5e3811e1192ce70d8cc03d5c3359": ("USDC", 6),
    "0x2791bca1f2de4661ed88a30c99a7a9449aa84174": ("USDC.e", 6),
    "0xc2132d05d31c914a87c6611c10748aeb04b58e8f": ("USDT", 6),
    "0xb97ef9ef8734c71904d8002f8b6bc66dd9c48a6e": ("USDC", 6),
    "0x9702230a8ea53601f5cd2dc00fdbc13d4df4a8c7": ("USDT", 6),
    "0:b113a994b5024a16719f69139328eb759596c38a25f59028b146fecdc3621dfe": ("USDT", 6),
    "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v": ("USDC", 6),
    "USDSwr9ApdHk5bvJKMjzff41FfuX8bSxdKcR81vTwcA": ("USDS", 6),
}

EXPLORERS = {
    "ethereum": "https://etherscan.io/token/{addr}",
    "base": "https://basescan.org/token/{addr}",
    "arbitrum": "https://arbiscan.io/token/{addr}",
    "optimism": "https://optimistic.etherscan.io/token/{addr}",
    "polygon": "https://polygonscan.com/token/{addr}",
    "avalanche": "https://snowtrace.io/token/{addr}",
    "ton": "https://tonviewer.com/{addr}",
    "solana": "https://solscan.io/account/{addr}",
    "hyperliquid": "https://app.hyperliquid.xyz/vaults/{addr}",
}

RECEIPT_ROLES = {"vault_receipt", "lp_receipt"}
COUNTERPARTY_ROLES = {"vault", "npm", "program"}
GROUND_TRUTH_CHAINS = [
    "polygon", "avalanche", "optimism", "base", "arbitrum", "ethereum",
    "hyperliquid", "ton", "solana", "real",
]

TABLE_COLUMNS = [
    "Wallet (label + address)",
    "Chain",
    "DeFi app",
    "Vault name + link",
    "Asset type",
    "Deposited (date)",
    "Withdrawn (date or \"open\")",
    "Amount deposited (USD)",
    "PnL (USD, %, APY)",
]


class HistoryError(Exception):
    def __init__(self, source: str, kind: str, detail: str):
        super().__init__(f"{source} {kind}: {detail}")
        self.source = source
        self.kind = kind
        self.detail = detail


@dataclass
class HttpResponse:
    status: int
    body: object


@dataclass
class LedgerRow:
    chain: str
    wallet: str
    ts: int
    tx_hash: str
    token_addr: str
    symbol: str
    direction: str  # "in" or "out" relative to wallet
    counterparty: str
    amount: float
    usd: float | None
    is_stable: bool
    is_spam: bool = False
    counterparty_is_contract: bool | None = None
    campaign: str | None = None
    decimals: int = 0
    amount_raw: str = ""


@dataclass
class Valuation:
    usd: float | None
    method: str
    stuck: bool = False


@dataclass
class FetchResult:
    chain: str
    rows: list
    source: str | None
    complete: bool
    attempts: list
    gaps: list


@dataclass
class Position:
    wallet: str
    label: str
    chain: str
    protocol: str
    vault: str
    link: str
    asset_type: str
    deposited_date: str
    withdrawn: str
    deposited: float | None
    proceeds: float | None
    rewards: float | None
    compensation: float | None
    current_value: float | None
    pnl: float | None
    pnl_pct: float | None
    apy: float | None
    counts_in_yield: bool
    notes: list = field(default_factory=list)
    gaps: list = field(default_factory=list)
    rewards_only: bool = False
    nonstable_reward_usd: float = 0.0
    days: float | None = None


@dataclass
class Report:
    positions: list
    gaps: list
    anchor: float | None
    residual: float | None
    text: str
    totals: dict


def norm_addr(chain: str, addr: str) -> str:
    if not addr:
        return ""
    if chain in EVM_CHAINS or chain == "hyperliquid":
        return addr.lower()
    if chain == "ton":
        return addr.lower()
    return addr


def is_spam_symbol(symbol: str) -> bool:
    return bool(symbol and SPAM_RE.search(symbol))


def iso_date(ts: int | None) -> str:
    if ts is None:
        return "unknown"
    return datetime.fromtimestamp(int(ts), timezone.utc).strftime("%Y-%m-%d")


def _money(n: float | None) -> str:
    if n is None:
        return "unknown"
    return f"{n:.2f}"


def flow_usd(row: LedgerRow) -> float | None:
    if row.is_spam:
        return None
    if row.usd is not None:
        return row.usd
    if row.is_stable:
        return row.amount * 1.0
    return None


def chain_plan(chain: str) -> dict:
    """How history is fetched for one chain, or the documented fallback."""
    c = (chain or "").lower().replace("re.al", "real")
    if c in EVM_CHAINS:
        return {
            "status": "supported",
            "fetchers": ["blockscout_v2", "blockscout_v1", "rabby"],
            "fallback": (
                "Paginate Blockscout v2 (next_page_params) and v1 "
                "(page/offset). On HTTP 403, a repeated page, or a shorter "
                "history, use Rabby GET /v1/user/all_history_list. "
                "api.debank.com is not called. Rabby prices are not NAVs."
            ),
        }
    if c == "ton":
        return {
            "status": "supported",
            "fetchers": ["tonapi"],
            "fallback": (
                "TonAPI /v2/accounts/{addr}/events, following next_from / "
                "before_lt until a short page. A full page without a cursor "
                "is truncated, not complete."
            ),
        }
    if c == "solana":
        return {
            "status": "supported",
            "fetchers": ["solana_rpc"],
            "fallback": (
                "getSignaturesForAddress with a before-cursor, then "
                "getTransaction. Wallet-owned token balance deltas become "
                "ledger rows. A repeated signature page is truncated."
            ),
        }
    if c == "hyperliquid":
        return {
            "status": "supported",
            "fetchers": ["hyperliquid_info"],
            "fallback": (
                "Info API userNonFundingLedgerUpdates (vaultDeposit / "
                "vaultWithdraw) plus userVaultEquities. The ledger method "
                "has no cursor; deposits absent from the payload are a gap, "
                "not a zero."
            ),
        }
    if c == "real":
        return {"status": "unsupported", "fetchers": [], "fallback": REAL_FALLBACK}
    return {
        "status": "unsupported",
        "fetchers": [],
        "fallback": f"No history fetcher for {chain}.",
    }


def load_registry(path: Path | None = None, extra: dict | None = None) -> dict:
    """Address registry plus the Merkl distributor on every EVM chain."""
    src = path or Path(__file__).with_name("protocol_registry.json")
    raw = json.loads(src.read_text())
    reg: dict = {}
    for key, meta in raw.items():
        chain, _, addr = key.partition(":")
        # ton keys are "ton:0:hex" — partition only splits the chain off once
        if chain == "ton":
            addr = key[len("ton:"):]
        reg[(chain, norm_addr(chain, addr))] = dict(meta)
    for chain in EVM_CHAINS:
        reg.setdefault(
            (chain, MERKL_DISTRIBUTOR),
            {
                "protocol": "Merkl",
                "vault": "Merkl distributor",
                "asset_type": "rewards",
                "role": "reward_distributor",
                "counts_in_yield": True,
                "link": "https://app.merkl.xyz/",
            },
        )
    if extra:
        for key, meta in extra.items():
            chain, _, addr = key.partition(":")
            if chain == "ton":
                addr = key[len("ton:"):]
            reg[(chain, norm_addr(chain, addr))] = dict(meta)
    return reg


def label_protocol(chain: str, addr: str, registry: dict) -> dict | None:
    """Protocol metadata for an address. The symbol is not consulted."""
    return registry.get((chain, norm_addr(chain, addr)))


# ── HTTP ──────────────────────────────────────────────────────────────────────

def request_headers() -> dict:
    return {"User-Agent": USER_AGENT, "Accept": "application/json"}


class UrllibClient:
    def __init__(self, timeout: int = 30):
        self.timeout = timeout

    def get(self, url: str) -> HttpResponse:
        req = urllib.request.Request(url, headers=request_headers())
        return self._open(req)

    def post(self, url: str, payload: dict) -> HttpResponse:
        data = json.dumps(payload).encode()
        headers = request_headers()
        headers["Content-Type"] = "application/json"
        req = urllib.request.Request(url, data=data, headers=headers)
        return self._open(req)

    def _open(self, req: urllib.request.Request) -> HttpResponse:
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                raw = resp.read().decode()
                return HttpResponse(resp.status, _parse_body(raw))
        except urllib.error.HTTPError as e:
            raw = e.read().decode(errors="replace")
            return HttpResponse(e.code, _parse_body(raw))


def _parse_body(raw: str):
    try:
        return json.loads(raw) if raw else {}
    except json.JSONDecodeError:
        return {"_raw": raw}


# ── Fetchers ──────────────────────────────────────────────────────────────────

def fetch_blockscout_v2(client, host: str, wallet: str) -> list:
    items: list = []
    seen: set = set()
    cursor = None
    while True:
        url = f"{host}/api/v2/addresses/{wallet}/token-transfers?type=ERC-20"
        if cursor:
            url += "&" + urllib.parse.urlencode(cursor)
        resp = client.get(url)
        if resp.status in (401, 403, 429):
            raise HistoryError("blockscout_v2", "denied", str(resp.status))
        if resp.status != 200 or not isinstance(resp.body, dict):
            raise HistoryError("blockscout_v2", "error", str(resp.status))
        batch = resp.body.get("items") or []
        nxt = resp.body.get("next_page_params")
        if not batch and not items:
            raise HistoryError("blockscout_v2", "empty", "no items")
        if nxt:
            key = tuple(sorted((str(k), str(v)) for k, v in nxt.items()))
            if key in seen:
                raise HistoryError("blockscout_v2", "truncated", "cursor repeated")
            seen.add(key)
        items.extend(batch)
        if not nxt:
            break
        cursor = nxt
        if len(items) > 200000:
            raise HistoryError("blockscout_v2", "truncated", "item cap")
    return items


def fetch_blockscout_v1(client, host: str, wallet: str, page_size: int = DEFAULT_PAGE_SIZE) -> list:
    """Page with offset=page_size. A repeated page is truncation, not success.

    The previous yield script asked for one page of ten thousand rows
    and stopped. A full page here always requests the next page.
    page_size stays well under that cap so a server that ignores `page`
    is caught by the repeated-hash check instead of being returned
    as complete.
    """
    rows: list = []
    seen_sigs: list = []
    page = 1
    while page < 10000:
        qs = urllib.parse.urlencode({
            "module": "account",
            "action": "tokentx",
            "address": wallet,
            "sort": "asc",
            "page": page,
            "offset": page_size,
        })
        resp = client.get(f"{host}/api?{qs}")
        if resp.status in (401, 403, 429):
            raise HistoryError("blockscout_v1", "denied", str(resp.status))
        if resp.status != 200 or not isinstance(resp.body, dict):
            raise HistoryError("blockscout_v1", "error", str(resp.status))
        status = str(resp.body.get("status"))
        result = resp.body.get("result")
        if status != "1":
            msg = str(resp.body.get("message") or result or "")
            if page == 1 and (result == [] or "no transaction" in msg.lower() or msg.lower().startswith("no")):
                raise HistoryError("blockscout_v1", "empty", msg[:200])
            if page > 1:
                break
            raise HistoryError("blockscout_v1", "error", msg[:200])
        if not isinstance(result, list):
            raise HistoryError("blockscout_v1", "error", "result is not a list")
        sig = tuple(t.get("hash") for t in result)
        if sig in seen_sigs:
            raise HistoryError(
                "blockscout_v1", "truncated",
                f"page {page} repeated a previous page; refusing a silent cap",
            )
        seen_sigs.append(sig)
        rows.extend(result)
        if len(result) < page_size:
            break
        page += 1
    else:
        raise HistoryError("blockscout_v1", "truncated", "page cap")
    if not rows:
        raise HistoryError("blockscout_v1", "empty", "no rows")
    return rows


def fetch_rabby_all(client, wallet: str, page_count: int = 20) -> tuple:
    """All-chain Rabby history. Returns (items, token_dict).

    start_time is an exclusive upper bound (DeBank/Rabby: entries earlier
    than start_time). A page that does not move the cursor is truncated.
    """
    items: list = []
    seen: set = set()
    token_dict: dict = {}
    start_time = None
    pages = 0
    while pages < 10000:
        params = {"id": wallet, "page_count": page_count}
        if start_time is not None:
            params["start_time"] = int(start_time)
        url = "https://api.rabby.io/v1/user/all_history_list?" + urllib.parse.urlencode(params)
        resp = client.get(url)
        if resp.status in (401, 403, 429):
            raise HistoryError("rabby", "denied", str(resp.status))
        if resp.status != 200 or not isinstance(resp.body, dict):
            raise HistoryError("rabby", "error", str(resp.status))
        batch = resp.body.get("history_list") or []
        token_dict.update(resp.body.get("token_dict") or {})
        if not batch:
            if not items:
                raise HistoryError("rabby", "empty", "no history")
            break
        new = []
        for it in batch:
            iid = it.get("id")
            ts = it.get("time_at")
            if iid in seen:
                continue
            if start_time is not None and ts is not None and ts >= start_time:
                continue
            seen.add(iid)
            new.append(it)
        if not new:
            raise HistoryError("rabby", "truncated", "page did not advance")
        items.extend(new)
        if len(batch) < page_count:
            break
        oldest = min(it["time_at"] for it in batch)
        if start_time is not None and oldest >= start_time:
            raise HistoryError("rabby", "truncated", "start_time did not move")
        start_time = oldest
        pages += 1
    else:
        raise HistoryError("rabby", "truncated", "page cap")
    return items, token_dict


def fetch_ton_events(client, account: str, limit: int = 100) -> list:
    events: list = []
    before = None
    seen_first: set = set()
    while True:
        params = {"limit": limit}
        if before is not None:
            params["before_lt"] = before
        url = f"https://tonapi.io/v2/accounts/{urllib.parse.quote(account)}/events?" + urllib.parse.urlencode(params)
        resp = client.get(url)
        if resp.status in (401, 403, 429):
            raise HistoryError("tonapi", "denied", str(resp.status))
        if resp.status != 200 or not isinstance(resp.body, dict):
            raise HistoryError("tonapi", "error", str(resp.status))
        batch = resp.body.get("events") or []
        if not batch:
            if not events:
                raise HistoryError("tonapi", "empty", "no events")
            break
        first = batch[0].get("event_id")
        if first in seen_first:
            raise HistoryError("tonapi", "truncated", "page did not advance")
        seen_first.add(first)
        events.extend(batch)
        nxt = resp.body.get("next_from")
        if not nxt:
            if len(batch) >= limit:
                raise HistoryError("tonapi", "truncated", "full page without next_from")
            break
        before = nxt
    return events


def fetch_solana_signatures(client, rpc: str, address: str, limit: int = 1000) -> list:
    sigs: list = []
    before = None
    seen: set = set()
    while True:
        cfg: dict = {"limit": limit}
        if before:
            cfg["before"] = before
        payload = {
            "jsonrpc": "2.0", "id": 1,
            "method": "getSignaturesForAddress",
            "params": [address, cfg],
        }
        resp = client.post(rpc, payload)
        if resp.status in (401, 403, 429):
            raise HistoryError("solana_rpc", "denied", str(resp.status))
        if resp.status != 200 or not isinstance(resp.body, dict):
            raise HistoryError("solana_rpc", "error", str(resp.status))
        batch = resp.body.get("result") or []
        if not batch:
            if not sigs:
                raise HistoryError("solana_rpc", "empty", "no signatures")
            break
        first = batch[0].get("signature")
        if first in seen:
            raise HistoryError("solana_rpc", "truncated", "page did not advance")
        for s in batch:
            seen.add(s.get("signature"))
        sigs.extend(batch)
        if len(batch) < limit:
            break
        before = batch[-1]["signature"]
    return sigs


def _score_rows(rows: list) -> tuple:
    txs = {r.tx_hash for r in rows}
    priced = sum(1 for r in rows if r.usd is not None)
    return (len(txs), priced, len(rows))


def fetch_evm_chains(wallet: str, chains: list, client, registry: dict,
                     page_size: int = DEFAULT_PAGE_SIZE) -> dict:
    """Per-chain ledger. Rabby is walked once and shared."""
    cache: dict = {}
    return {
        chain: _fetch_one_evm(wallet, chain, client, registry, page_size, cache)
        for chain in chains
    }


def _rabby_cached(client, wallet: str, cache: dict):
    if "exc" in cache:
        raise cache["exc"]
    if "items" not in cache:
        try:
            cache["items"], cache["token_dict"] = fetch_rabby_all(client, wallet)
        except HistoryError as e:
            cache["exc"] = e
            raise
    return cache["items"], cache["token_dict"]


def _fetch_one_evm(wallet, chain, client, registry, page_size, cache) -> FetchResult:
    host = EVM_CHAINS[chain]["blockscout"]
    successes = []
    failures = []

    def _take(source, producer, normalizer):
        try:
            raw = producer()
        except HistoryError as e:
            if e.kind == "empty":
                successes.append((source, []))
            else:
                failures.append(e)
            return
        rows = normalizer(raw)
        successes.append((source, rows))

    _take(
        "blockscout_v2",
        lambda: fetch_blockscout_v2(client, host, wallet),
        lambda raw: normalize_blockscout_v2(raw, wallet, chain, registry),
    )
    _take(
        "blockscout_v1",
        lambda: fetch_blockscout_v1(client, host, wallet, page_size),
        lambda raw: normalize_blockscout_v1(raw, wallet, chain, registry),
    )

    def _rabby():
        items, token_dict = _rabby_cached(client, wallet, cache)
        rows = normalize_rabby(items, token_dict, wallet, chain, registry)
        if not rows:
            raise HistoryError("rabby", "empty", "no transfers on this chain")
        return rows

    try:
        rows = _rabby()
        successes.append(("rabby", rows))
    except HistoryError as e:
        if e.kind == "empty":
            successes.append(("rabby", []))
        else:
            failures.append(e)

    gaps = [f"{e.source} {e.kind}: {e.detail}" for e in failures]
    nonempty = [(name, rows) for name, rows in successes if rows]
    if not nonempty:
        complete = not failures
        return FetchResult(chain, [], successes[0][0] if successes else None, complete, failures, gaps)

    best_name, best_rows = max(nonempty, key=lambda nr: _score_rows(nr[1]))
    for name, rows in nonempty:
        if name == best_name:
            continue
        if len({r.tx_hash for r in rows}) != len({r.tx_hash for r in best_rows}):
            gaps.append(
                f"{name} returned {len(rows)} transfers; used {best_name} ({len(best_rows)})"
            )
    return FetchResult(chain, best_rows, best_name, True, failures, gaps)


# ── Normalizers ───────────────────────────────────────────────────────────────

def _stable_info(chain: str, addr: str):
    return STABLES.get(norm_addr(chain, addr)) or STABLES.get(addr)


def _row_from_parties(*, chain, wallet, tx, ts, token, symbol, decimals, amount,
                      raw, frm, to, registry, price=None, spam=False,
                      campaign=None, contract_flag=None) -> LedgerRow | None:
    w = norm_addr(chain, wallet)
    frm_n = norm_addr(chain, frm)
    to_n = norm_addr(chain, to)
    token_n = norm_addr(chain, token)
    if to_n == w:
        direction, counterparty = "in", frm_n
    elif frm_n == w:
        direction, counterparty = "out", to_n
    else:
        return None
    symbol = (symbol or "").replace("USD\u20ae", "USDT")
    meta = registry.get((chain, token_n))
    is_stable = _stable_info(chain, token_n) is not None
    if is_stable:
        usd = float(amount) * 1.0
        if _stable_info(chain, token_n):
            symbol = symbol or _stable_info(chain, token_n)[0]
    elif meta and meta.get("role") in RECEIPT_ROLES:
        # Never take a Rabby/DeBank price as a receipt NAV.
        usd = None
    elif price is not None:
        usd = float(amount) * float(price)
    else:
        usd = None
    return LedgerRow(
        chain=chain, wallet=w, ts=int(ts), tx_hash=tx, token_addr=token_n,
        symbol=symbol or "", direction=direction, counterparty=counterparty,
        amount=float(amount), usd=usd, is_stable=is_stable,
        is_spam=spam or is_spam_symbol(symbol),
        counterparty_is_contract=contract_flag, campaign=campaign,
        decimals=int(decimals or 0), amount_raw=str(raw),
    )


def normalize_blockscout_v1(transfers: list, wallet: str, chain: str, registry: dict) -> list:
    rows = []
    for t in transfers:
        decimals = int(t.get("tokenDecimal") or 0)
        raw = str(t.get("value") or "0")
        try:
            amount = int(raw) / (10 ** decimals) if decimals else float(raw)
        except ValueError:
            amount = 0.0
        row = _row_from_parties(
            chain=chain, wallet=wallet, tx=t.get("hash") or "",
            ts=int(t.get("timeStamp") or 0), token=t.get("contractAddress") or "",
            symbol=t.get("tokenSymbol") or "", decimals=decimals, amount=amount,
            raw=raw, frm=t.get("from") or "", to=t.get("to") or "",
            registry=registry,
        )
        if row:
            rows.append(row)
    return rows


def _parse_ts(value) -> int:
    if isinstance(value, (int, float)):
        return int(value)
    text = str(value).replace("Z", "+00:00")
    return int(datetime.fromisoformat(text).timestamp())


def normalize_blockscout_v2(items: list, wallet: str, chain: str, registry: dict) -> list:
    rows = []
    for it in items:
        token = it.get("token") or {}
        total = it.get("total") or {}
        decimals = int(token.get("decimals") or total.get("decimals") or 0)
        raw = str(total.get("value") or "0")
        try:
            amount = int(raw) / (10 ** decimals) if decimals else float(raw)
        except ValueError:
            amount = 0.0
        frm = (it.get("from") or {}).get("hash") or ""
        to = (it.get("to") or {}).get("hash") or ""
        row = _row_from_parties(
            chain=chain, wallet=wallet, tx=it.get("tx_hash") or it.get("txhash") or "",
            ts=_parse_ts(it.get("timestamp") or 0), token=token.get("address") or "",
            symbol=token.get("symbol") or "", decimals=decimals, amount=amount,
            raw=raw, frm=frm, to=to, registry=registry,
        )
        if row:
            rows.append(row)
    return rows


def _parse_token_id(token_id: str) -> str:
    text = token_id or ""
    idx = text.find("0x")
    if idx >= 0:
        return text[idx:]
    return text


def _chain_from_rabby(name: str) -> str | None:
    n = (name or "").lower()
    for chain, names in RABBY_CHAIN_NAMES.items():
        if n in names:
            return chain
    return None


def normalize_rabby(items: list, token_dict: dict, wallet: str, chain: str, registry: dict) -> list:
    rows = []
    for it in items:
        if _chain_from_rabby(it.get("chain") or "") != chain:
            continue
        if it.get("tx") and it["tx"].get("status") not in (None, 1, "1"):
            continue
        scam = bool(it.get("is_scam"))
        cex = bool(it.get("cex_id"))
        campaign = it.get("campaign")
        for side in ("sends", "receives"):
            for leg in it.get(side) or []:
                token_id = leg.get("token_id") or ""
                addr = _parse_token_id(token_id)
                meta = token_dict.get(token_id) or token_dict.get(addr) or {}
                symbol = meta.get("symbol") or ""
                decimals = int(meta.get("decimals") or 0)
                amount = float(leg.get("amount") or 0)
                if side == "sends":
                    frm, to = wallet, leg.get("to_addr") or it.get("other_addr") or ""
                else:
                    frm, to = leg.get("from_addr") or it.get("other_addr") or "", wallet
                row = _row_from_parties(
                    chain=chain, wallet=wallet, tx=it.get("id") or "",
                    ts=int(it.get("time_at") or 0), token=addr, symbol=symbol,
                    decimals=decimals, amount=amount, raw=str(amount),
                    frm=frm, to=to, registry=registry,
                    price=leg.get("price"), spam=scam, campaign=campaign,
                    contract_flag=False if cex else None,
                )
                if row:
                    rows.append(row)
    return rows


def normalize_ton_events(events: list, wallet: str, registry: dict) -> list:
    rows = []
    w = norm_addr("ton", wallet)
    for ev in events:
        ts = int(ev.get("timestamp") or 0)
        eid = ev.get("event_id") or ""
        for act in ev.get("actions") or []:
            if act.get("status") == "failed":
                continue
            jt = act.get("JettonTransfer") or act.get("jetton_transfer")
            if not jt:
                continue
            jetton = jt.get("jetton") or {}
            symbol = (jetton.get("symbol") or "").replace("USD\u20ae", "USDT")
            master = jetton.get("address") or ""
            decimals = int(jetton.get("decimals") or 6)
            raw = str(jt.get("amount") or "0")
            try:
                amount = int(raw) / (10 ** decimals)
            except ValueError:
                amount = float(raw)
            sender = (jt.get("sender") or {}).get("address") or ""
            recip = (jt.get("recipient") or {}).get("address") or ""
            row = _row_from_parties(
                chain="ton", wallet=w, tx=eid, ts=ts, token=master,
                symbol=symbol, decimals=decimals, amount=amount, raw=raw,
                frm=sender, to=recip, registry=registry,
            )
            if row:
                rows.append(row)
    return rows


def normalize_solana_tx(tx: dict, wallet: str, registry: dict) -> list:
    """Wallet-owned SPL balance deltas. Positive delta is an inflow."""
    meta = tx.get("meta") or {}
    if meta.get("err"):
        return []
    sig = (tx.get("transaction") or {}).get("signatures", [""])[0] if isinstance(tx.get("transaction"), dict) else tx.get("signature") or ""
    block_time = int(tx.get("blockTime") or 0)
    pre = meta.get("preTokenBalances") or []
    post = meta.get("postTokenBalances") or []

    def totals(bals):
        out = {}
        for b in bals:
            if b.get("owner") != wallet:
                continue
            mint = b.get("mint") or ""
            ui = (b.get("uiTokenAmount") or {}).get("uiAmount")
            out[mint] = out.get(mint, 0.0) + float(ui or 0)
        return out

    def owner_delta(mint):
        deltas = {}
        for b in pre:
            if b.get("mint") != mint:
                continue
            ui = float((b.get("uiTokenAmount") or {}).get("uiAmount") or 0)
            deltas[b.get("owner")] = deltas.get(b.get("owner"), 0.0) - ui
        for b in post:
            if b.get("mint") != mint:
                continue
            ui = float((b.get("uiTokenAmount") or {}).get("uiAmount") or 0)
            deltas[b.get("owner")] = deltas.get(b.get("owner"), 0.0) + ui
        return deltas

    rows = []
    before, after = totals(pre), totals(post)
    for mint in set(before) | set(after):
        delta = after.get(mint, 0.0) - before.get(mint, 0.0)
        if abs(delta) < 1e-9:
            continue
        direction = "in" if delta > 0 else "out"
        deltas = owner_delta(mint)
        counterparty = "unknown"
        best = 0.0
        for owner, d in deltas.items():
            if owner == wallet or owner is None:
                continue
            if direction == "in" and d < -1e-9 and abs(d) > best:
                best, counterparty = abs(d), owner
            if direction == "out" and d > 1e-9 and abs(d) > best:
                best, counterparty = abs(d), owner
        amount = abs(delta)
        row = _row_from_parties(
            chain="solana", wallet=wallet, tx=sig or tx.get("signature") or "",
            ts=block_time, token=mint, symbol="", decimals=0, amount=amount,
            raw=str(amount),
            frm=counterparty if direction == "in" else wallet,
            to=wallet if direction == "in" else counterparty,
            registry=registry,
        )
        if row:
            rows.append(row)
    return rows


def parse_hyperliquid(ledger_updates: list, equities: list, wallet: str) -> tuple:
    """Vault deposits/withdrawals plus a valuation map from current equity."""
    w = norm_addr("hyperliquid", wallet)
    rows = []
    vals = {}
    for ev in ledger_updates or []:
        delta = ev.get("delta") or {}
        typ = delta.get("type")
        if typ not in ("vaultDeposit", "vaultWithdraw"):
            continue
        vault = norm_addr("hyperliquid", delta.get("vault") or "")
        usdc = float(delta.get("usdc") or 0)
        raw_t = int(ev.get("time") or 0)
        ts = raw_t // 1000 if raw_t > 10**12 else raw_t
        direction = "out" if typ == "vaultDeposit" else "in"
        rows.append(LedgerRow(
            chain="hyperliquid", wallet=w, ts=ts,
            tx_hash=f"hl:{typ}:{ts}:{vault}",
            token_addr="hyperliquid:usdc", symbol="USDC",
            direction=direction, counterparty=vault, amount=usdc, usd=usdc,
            is_stable=True, counterparty_is_contract=True,
        ))
    for eq in equities or []:
        vault = norm_addr("hyperliquid", eq.get("vaultAddress") or "")
        vals[(w, "hyperliquid", vault)] = Valuation(
            usd=float(eq.get("equity") or 0),
            method="hyperliquid userVaultEquities",
        )
    return rows, vals


# ── Merkl reasons ─────────────────────────────────────────────────────────────

def apply_merkl_reasons(rows: list, payload, registry: dict) -> None:
    """Attach campaign reasons to distributor inflows of the same size.

    Matching is amount + token + chain. An inflow with no reason is still
    a reward row later; it is not dropped here.
    """
    if not payload:
        return
    want = []
    chains = payload if isinstance(payload, list) else [payload]
    for block in chains:
        cid = block.get("chainId")
        if cid is None and isinstance(block.get("chain"), dict):
            cid = block["chain"].get("id")
        chain = ID_TO_CHAIN.get(int(cid)) if cid is not None else block.get("chain_name")
        if not chain:
            continue
        for reward in block.get("rewards") or []:
            token = reward.get("token") or {}
            addr = norm_addr(chain, token.get("address") or "")
            decimals = int(token.get("decimals") or 0)
            parts = reward.get("breakdowns") or reward.get("breakdown") or []
            for part in parts:
                reason = part.get("reason")
                if not reason:
                    continue
                raw = part.get("claimed")
                if raw is None:
                    raw = part.get("amount")
                if raw is None:
                    continue
                amount = int(raw) / (10 ** decimals) if decimals and not isinstance(raw, float) else float(raw)
                if amount <= 0:
                    continue
                want.append((chain, addr, amount, reason))
    used = set()
    for row in rows:
        if row.direction != "in" or row.campaign or row.is_spam:
            continue
        cp = registry.get((row.chain, norm_addr(row.chain, row.counterparty)))
        if not cp or cp.get("role") != "reward_distributor":
            continue
        for i, (chain, addr, amount, reason) in enumerate(want):
            if i in used or chain != row.chain:
                continue
            if addr and norm_addr(chain, row.token_addr) != addr:
                continue
            if abs(row.amount - amount) > 0.02:
                continue
            row.campaign = reason
            used.add(i)
            break


# ── Positions ─────────────────────────────────────────────────────────────────

@dataclass
class _Acc:
    wallet: str
    chain: str
    key: str
    cost: float = 0.0
    cost_unknown: bool = False
    proceeds: float = 0.0
    proceeds_unknown: bool = False
    rewards: float = 0.0
    rewards_unknown: bool = False
    compensation: float = 0.0
    compensation_unknown: bool = False
    nonstable_reward_usd: float = 0.0
    receipt_net: float = 0.0
    saw_receipt: bool = False
    first_ts: int | None = None
    last_exit_ts: int | None = None
    last_ts: int | None = None
    deposit_count: int = 0
    symbol: str = ""
    rewards_only: bool = False
    protocol_override: str | None = None
    vault_override: str | None = None
    asset_override: str | None = None
    campaigns: list = field(default_factory=list)
    key_kind: str = ""


def _add(acc: _Acc, bucket: str, usd: float | None) -> None:
    if usd is None:
        setattr(acc, bucket + "_unknown", True)
        return
    setattr(acc, bucket, getattr(acc, bucket) + usd)


def _is_distributor(chain: str, addr: str, registry: dict) -> bool:
    meta = registry.get((chain, norm_addr(chain, addr)))
    return bool(meta and meta.get("role") == "reward_distributor")


def _tx_keys(tx_rows: list, registry: dict) -> tuple:
    receipt = []
    for r in tx_rows:
        if r.is_spam:
            continue
        meta = registry.get((r.chain, norm_addr(r.chain, r.token_addr)))
        if meta and meta.get("role") in RECEIPT_ROLES:
            receipt.append(norm_addr(r.chain, r.token_addr))
    if receipt:
        return list(dict.fromkeys(receipt)), "receipt"
    # A withdrawal can move only the underlying. The vault is then the
    # counterparty, whether the registry lists it as the receipt token
    # or as the pool / position manager.
    position_roles = RECEIPT_ROLES | COUNTERPARTY_ROLES
    cps = []
    for r in tx_rows:
        if r.is_spam:
            continue
        meta = registry.get((r.chain, norm_addr(r.chain, r.counterparty)))
        if meta and meta.get("role") in position_roles:
            cps.append(norm_addr(r.chain, r.counterparty))
    if cps:
        return list(dict.fromkeys(cps)), "counterparty"
    if not any(r.is_stable and not r.is_spam for r in tx_rows):
        return [], ""
    discovered = []
    for r in tx_rows:
        if r.is_stable or r.is_spam:
            continue
        if _is_distributor(r.chain, r.counterparty, registry):
            continue
        meta = registry.get((r.chain, norm_addr(r.chain, r.token_addr)))
        if meta and meta.get("role") in ("reward_distributor", "bridge", "reward_token", "tracked_asset"):
            continue
        discovered.append(norm_addr(r.chain, r.token_addr))
    if discovered:
        return list(dict.fromkeys(discovered)), "discovered"
    return [], ""


def build_positions(rows: list, registry: dict, *, now_ts: int | None,
                    valuator=None, labels=None, owned=None) -> tuple:
    """Group ledger rows into one position per wallet / chain / vault."""
    labels = labels or {}
    owned = {norm_addr("ethereum", a) if a.startswith("0x") else a for a in (owned or set())}
    accs: dict = {}
    gaps: list = []

    def acc_for(wallet, chain, key) -> _Acc:
        k = (wallet, chain, key)
        if k not in accs:
            accs[k] = _Acc(wallet=wallet, chain=chain, key=key)
        return accs[k]

    consumed = set()
    for r in rows:
        if r.direction != "in" or r.is_spam:
            continue
        if not _is_distributor(r.chain, r.counterparty, registry):
            continue
        usd = flow_usd(r)
        cp_meta = registry.get((r.chain, norm_addr(r.chain, r.counterparty))) or {}
        link = COMPENSATION_LINKS.get(r.campaign or "")
        if link and link["chain"] == r.chain:
            acc = acc_for(r.wallet, r.chain, norm_addr(r.chain, link["vault"]))
            _add(acc, "compensation", usd)
            acc.campaigns.append(r.campaign)
            acc.last_ts = max(acc.last_ts or 0, r.ts)
            consumed.add(id(r))
            continue
        targets = [norm_addr(r.chain, a) for a in (cp_meta.get("rewards_for") or [])]
        if len(targets) == 1:
            acc = acc_for(r.wallet, r.chain, targets[0])
            _add(acc, "rewards", usd)
            if not r.is_stable and usd is not None:
                acc.nonstable_reward_usd += usd
            acc.last_ts = max(acc.last_ts or 0, r.ts)
            consumed.add(id(r))
            continue
        if len(targets) > 1:
            gaps.append(
                f"{r.chain} {r.symbol} reward from {r.counterparty} matches several vaults; kept as its own row"
            )
        key = "rewards:" + norm_addr(r.chain, r.counterparty) + ":" + norm_addr(r.chain, r.token_addr)
        acc = acc_for(r.wallet, r.chain, key)
        acc.rewards_only = True
        acc.protocol_override = cp_meta.get("protocol") or "Rewards"
        acc.vault_override = f"{r.symbol or 'token'} rewards"
        acc.asset_override = "reward token"
        acc.symbol = r.symbol
        _add(acc, "rewards", usd)
        if not r.is_stable and usd is not None:
            acc.nonstable_reward_usd += usd
        if usd is None:
            gaps.append(
                f"{r.chain} reward {r.symbol or r.token_addr} from {r.counterparty} "
                "has no price; kept as unknown, not $0"
            )
        acc.first_ts = acc.first_ts or r.ts
        acc.last_ts = r.ts
        consumed.add(id(r))

    grouped: dict = {}
    for r in rows:
        grouped.setdefault((r.wallet, r.chain, r.tx_hash), []).append(r)
    ordered = sorted(grouped.values(), key=lambda tx: min(x.ts for x in tx))

    for tx_rows in ordered:
        live = [r for r in tx_rows if id(r) not in consumed and not r.is_spam]
        if not live:
            continue
        keys, kind = _tx_keys(live, registry)
        if len(keys) != 1:
            if len(keys) > 1:
                gaps.append(f"tx {live[0].tx_hash} touches multiple positions; not split")
            continue
        key = keys[0]
        wallet, chain = live[0].wallet, live[0].chain
        acc = acc_for(wallet, chain, key)
        acc.key_kind = kind
        for r in live:
            token_n = norm_addr(chain, r.token_addr)
            cp_n = norm_addr(chain, r.counterparty)
            if kind in ("receipt", "discovered") and token_n == key:
                if cp_n in owned or (r.counterparty in owned):
                    gaps.append(
                        f"{chain} inter-wallet receipt transfer in {r.tx_hash}; principal not reallocated"
                    )
                acc.saw_receipt = True
                acc.symbol = acc.symbol or r.symbol
                acc.receipt_net += r.amount if r.direction == "in" else -r.amount
                acc.last_ts = max(acc.last_ts or 0, r.ts)
                continue
            if kind == "counterparty" and not r.is_stable and not _is_distributor(chain, r.counterparty, registry):
                acc.saw_receipt = True
                acc.symbol = acc.symbol or r.symbol
                acc.receipt_net += r.amount if r.direction == "in" else -r.amount
                acc.last_ts = max(acc.last_ts or 0, r.ts)
                continue
            usd = flow_usd(r)
            if r.direction == "out":
                _add(acc, "cost", usd)
                acc.deposit_count += 1
                acc.first_ts = r.ts if acc.first_ts is None else min(acc.first_ts, r.ts)
            else:
                _add(acc, "proceeds", usd)
                acc.last_exit_ts = r.ts
            acc.last_ts = max(acc.last_ts or 0, r.ts)
            acc.symbol = acc.symbol or r.symbol

    positions = []
    for acc in accs.values():
        positions.append(_finalize(acc, registry, now_ts, valuator, labels, gaps))
    positions.sort(key=lambda p: (p.chain, p.protocol, p.vault, p.wallet))
    return positions, gaps


def _finalize(acc: _Acc, registry, now_ts, valuator, labels, gaps) -> Position:
    meta = registry.get((acc.chain, acc.key if not acc.key.startswith("rewards:") else ""))
    # rewards-only keys are not registry addresses
    if acc.key.startswith("rewards:"):
        meta = None
    protocol = acc.protocol_override or (meta or {}).get("protocol") or "Unidentified"
    vault = acc.vault_override or (meta or {}).get("vault") or (acc.symbol or acc.key)
    if protocol == "Unidentified":
        vault = f"{acc.symbol or acc.key} (unregistered)"
        gaps.append(
            f"{acc.chain} {acc.symbol or acc.key} has no registry entry; "
            "labeled Unidentified. The symbol was not used to guess a protocol."
        )
    link = (meta or {}).get("link") or EXPLORERS.get(acc.chain, "{addr}").format(addr=acc.key)
    asset = acc.asset_override or (meta or {}).get("asset_type") or "unknown"
    counts = (meta or {}).get("counts_in_yield", True)
    if acc.rewards_only:
        counts = True

    closed_by_ledger = acc.saw_receipt and acc.receipt_net <= DUST
    valuation = None
    if valuator and not closed_by_ledger:
        valuation = valuator(acc.wallet, acc.chain, acc.key)

    notes = []
    pos_gaps = []
    if closed_by_ledger:
        status, cur = "closed", 0.0
    elif valuation is not None and (valuation.stuck or (valuation.usd or 0) > 0):
        status, cur = "open", valuation.usd
        if valuation.stuck:
            notes.append(
                f"STUCK: withdrawable treated as {valuation.method}. "
                "Paper share value is not counted."
            )
            cur = 0.0 if valuation.usd is None else valuation.usd
    elif valuation is not None and not valuation.stuck and (valuation.usd or 0) == 0:
        status, cur = "closed", 0.0
    elif (
        not acc.saw_receipt and acc.deposit_count and acc.last_exit_ts
        and acc.first_ts and acc.last_exit_ts >= acc.first_ts
        and not acc.cost_unknown and not acc.proceeds_unknown
    ):
        status, cur = "closed", 0.0
    else:
        status, cur = "open", valuation.usd if valuation else None
        if cur is None and not acc.rewards_only:
            pos_gaps.append("current value unknown; no valuation supplied")

    if not acc.rewards_only and acc.deposit_count == 0 and (acc.proceeds or acc.proceeds_unknown) and not acc.compensation:
        acc.cost_unknown = True
        pos_gaps.append("deposit leg not in the fetched history; PnL not computed")

    deposited = None if acc.cost_unknown else (0.0 if acc.rewards_only else acc.cost)
    proceeds = None if acc.proceeds_unknown else acc.proceeds
    rewards = None if acc.rewards_unknown else acc.rewards
    compensation = None if acc.compensation_unknown else acc.compensation

    pnl = None
    if acc.rewards_only:
        pnl = rewards
    elif any(p is None for p in (proceeds, rewards, compensation, cur, deposited)):
        pnl = None
    else:
        pnl = proceeds + rewards + compensation + cur - deposited

    end = None
    if acc.first_ts:
        if status == "closed" and acc.last_exit_ts:
            end = acc.last_exit_ts
        elif status == "open" and now_ts:
            end = now_ts
        elif status == "open" and now_ts is None and not acc.rewards_only:
            pos_gaps.append("now_ts not supplied; APY unknown for an open position")
    if acc.rewards_only and acc.last_ts:
        end = acc.last_ts
    days = None
    if acc.first_ts and end:
        days = max((end - acc.first_ts) / 86400, 1.0) if end == acc.first_ts else (end - acc.first_ts) / 86400

    pnl_pct = None
    apy = None
    if pnl is not None and deposited:
        pnl_pct = pnl / deposited * 100
        if days:
            apy = pnl_pct * (365 / days)

    if compensation:
        notes.append(
            f"deposited {_money(deposited)}, recovered {_money(proceeds)}, "
            f"compensation {_money(compensation)} ({', '.join(acc.campaigns) or 'linked'}), "
            f"current {_money(cur)}, net {_money(pnl)}. Compensation is not netted silently."
        )
    if acc.campaigns:
        notes.append("incident: " + "; ".join(
            COMPENSATION_LINKS[c]["incident"] for c in acc.campaigns if c in COMPENSATION_LINKS
        ))

    withdrawn = "open" if status == "open" else iso_date(acc.last_exit_ts or acc.last_ts)
    if acc.rewards_only:
        withdrawn = iso_date(acc.last_ts)
        notes.append("rewards; no principal deposited")

    label = labels.get(acc.wallet) or labels.get(acc.wallet.lower()) or acc.wallet[:8]
    return Position(
        wallet=acc.wallet, label=label, chain=acc.chain, protocol=protocol,
        vault=vault, link=link, asset_type=asset,
        deposited_date=iso_date(acc.first_ts), withdrawn=withdrawn,
        deposited=deposited, proceeds=proceeds, rewards=rewards,
        compensation=compensation, current_value=cur, pnl=pnl,
        pnl_pct=pnl_pct, apy=apy, counts_in_yield=bool(counts),
        notes=[n for n in notes if n], gaps=pos_gaps, rewards_only=acc.rewards_only,
        nonstable_reward_usd=acc.nonstable_reward_usd, days=days,
    )


def reward_resale_gaps(rows: list, registry: dict) -> list:
    """A reward booked at claim price, then swapped to stables, would be counted twice."""
    claimed = {}
    for r in rows:
        if r.direction != "in" or r.is_stable or r.is_spam:
            continue
        if not _is_distributor(r.chain, r.counterparty, registry):
            continue
        key = (r.wallet, r.chain, norm_addr(r.chain, r.token_addr))
        claimed[key] = claimed.get(key, 0.0) + r.amount
    gaps = []
    seen = set()
    for r in rows:
        key = (r.wallet, r.chain, norm_addr(r.chain, r.token_addr))
        if r.direction != "out" or key not in claimed or key in seen:
            continue
        seen.add(key)
        gaps.append(
            f"{r.chain} {r.symbol or r.token_addr} was claimed as a reward and later sent out. "
            "If that send was a swap into stables, do not add the swap proceeds on top of the "
            "claim-time reward — review before quoting the total."
        )
    return gaps


def bridge_gaps(rows: list, registry: dict) -> list:
    gaps = []
    for r in rows:
        meta = registry.get((r.chain, norm_addr(r.chain, r.counterparty)))
        if not meta or meta.get("role") != "bridge" or r.direction != "out":
            continue
        dest = meta.get("destination")
        if dest == "real":
            gaps.append(
                f"{r.chain}: sent {r.amount:g} {r.symbol or r.token_addr} to {r.counterparty}. "
                f"{REAL_FALLBACK}"
            )
        else:
            gaps.append(f"{r.chain}: bridge outflow of {r.amount:g} {r.symbol} to {r.counterparty}")
    return gaps


def capital_flows(rows: list, owned: set, registry: dict) -> tuple:
    """Stable flows that cross the owned-set boundary.

    Protocol contracts are not capital. Bridges and explicit EOAs are.
    A counterparty with counterparty_is_contract left unknown is not
    guessed into either bucket.
    """
    owned_n = set()
    for a in owned:
        owned_n.add(a)
        owned_n.add(a.lower())
    cin = cout = 0.0
    incomplete = False
    for r in rows:
        if not r.is_stable or r.is_spam:
            continue
        usd = flow_usd(r)
        if usd is None:
            incomplete = True
            continue
        cp = norm_addr(r.chain, r.counterparty)
        if cp in owned_n or r.counterparty in owned_n:
            continue
        meta = registry.get((r.chain, cp))
        is_bridge = bool(meta and meta.get("role") == "bridge")
        is_eoa = r.counterparty_is_contract is False
        if not is_bridge and not is_eoa:
            continue
        if r.direction == "in":
            cin += usd
        else:
            cout += usd
    return cin, cout, incomplete


def idle_stables(rows: list) -> tuple:
    total = 0.0
    unknown = False
    for r in rows:
        if not r.is_stable or r.is_spam:
            continue
        usd = flow_usd(r)
        if usd is None:
            unknown = True
            continue
        total += usd if r.direction == "in" else -usd
    return total, unknown


def assert_idle_sanity(idle_rpc: float, idle_flow: float) -> None:
    """Refuse a PnL when the live stable balance and the ledger disagree."""
    diff = abs(idle_rpc - idle_flow)
    tol = max(500.0, 0.03 * abs(idle_flow))
    if diff > tol:
        raise RuntimeError(
            f"RPC current-value read failed: idle_rpc=${idle_rpc:.2f} vs "
            f"idle_flow=${idle_flow:.2f} (diff ${diff:.2f} exceeds tolerance "
            f"${tol:.2f}) — refusing to emit a PnL number"
        )


def audit(rows: list, registry: dict, *, now_ts: int | None = None, valuator=None,
          labels=None, owned=None, cluster: bool = True, idle_rpc: float | None = None,
          merkl_payload=None, fetch_notes=None) -> Report:
    """Positions, anchor, and the history-audit table.

    `owned` is the whole book. In cluster mode, transfers between those
    wallets are internal. Pass cluster=False to count every other address
    as outside the book.
    """
    labels = labels or {}
    owned_set = set(owned or [])
    if not cluster:
        owned_set = set()
    apply_merkl_reasons(rows, merkl_payload, registry)
    positions, gaps = build_positions(
        rows, registry, now_ts=now_ts, valuator=valuator, labels=labels, owned=owned_set,
    )
    gaps.extend(bridge_gaps(rows, registry))
    gaps.extend(reward_resale_gaps(rows, registry))
    gaps.extend(fetch_notes or [])
    for p in positions:
        gaps.extend(f"{p.chain} {p.vault}: {g}" for g in p.gaps)

    idle, idle_unknown = idle_stables(rows)
    if idle_rpc is not None:
        if idle_unknown:
            gaps.append("idle RPC sanity skipped: a stable transfer has no USD value")
        else:
            assert_idle_sanity(idle_rpc, idle)

    cin, cout, cap_unknown = capital_flows(rows, owned_set, registry)
    cur_open = 0.0
    pos_unknown = False
    book_pnl = 0.0
    nonstable = 0.0
    for p in positions:
        if not p.counts_in_yield:
            continue
        if p.pnl is None:
            pos_unknown = True
        else:
            book_pnl += p.pnl
            nonstable += p.nonstable_reward_usd
        if p.withdrawn == "open":
            if p.current_value is None:
                pos_unknown = True
            else:
                cur_open += p.current_value

    anchor = None
    residual = None
    if idle_unknown or cap_unknown or pos_unknown:
        gaps.append(
            "conservation not closed: an unpriced stable, an open position without "
            "a current value, or an unclassified flow is in the book. No residual was invented."
        )
    else:
        anchor = idle + cur_open + cout - cin
        # Non-stable reward tokens add to position PnL without moving stable idle.
        stable_pnl = book_pnl - nonstable
        residual = anchor - stable_pnl
        if abs(nonstable) > ANCHOR_TOLERANCE:
            gaps.append(
                f"non-stable rewards included in position PnL but outside the stable "
                f"conservation anchor: ${nonstable:.2f}"
            )
        if abs(residual) > ANCHOR_TOLERANCE:
            positions.append(Position(
                wallet="", label="—", chain="—", protocol="Unattributed",
                vault="anchor residual", link="", asset_type="residual",
                deposited_date="unknown", withdrawn="unknown",
                deposited=None, proceeds=None, rewards=None, compensation=None,
                current_value=None, pnl=residual, pnl_pct=None, apy=None,
                counts_in_yield=False,
                notes=["explicit residual so the position sum is not a silent bucket"],
            ))
            gaps.append(f"unattributed residual ${residual:.2f} added as its own row")
            residual = 0.0

    unclassified = [
        r for r in rows
        if r.is_stable and not r.is_spam and r.counterparty_is_contract is None
        and registry.get((r.chain, norm_addr(r.chain, r.counterparty))) is None
        and norm_addr(r.chain, r.counterparty) not in {a.lower() for a in owned_set}
    ]
    if unclassified:
        gaps.append(
            f"{len(unclassified)} stable transfers have an unclassified counterparty "
            "(not marked contract or EOA, not in the registry). They are not guessed into capital or yield."
        )

    text = render_report(positions, gaps, anchor, idle, cin, cout)
    totals = _totals(positions)
    return Report(positions, gaps, anchor, residual, text, totals)


def _totals(positions: list) -> dict:
    dep = pnl = 0.0
    dep_days = 0.0
    excluded = 0
    yield_pnl = 0.0
    for p in positions:
        if p.protocol == "Unattributed":
            continue
        if p.pnl is None or p.deposited is None:
            excluded += 1
            continue
        dep += p.deposited
        pnl += p.pnl
        if p.counts_in_yield:
            yield_pnl += p.pnl
        if p.days and p.deposited:
            dep_days += p.deposited * p.days
    blended = None
    if dep and dep_days:
        weighted_days = dep_days / dep
        blended = (pnl / dep) * (365 / weighted_days) * 100
    return {
        "deposited": dep,
        "pnl": pnl,
        "yield_pnl": yield_pnl,
        "blended_apy": blended,
        "excluded": excluded,
    }


def _pnl_cell(p: Position) -> str:
    if p.pnl is None:
        return "unknown"
    pct = f"{p.pnl_pct:.2f}%" if p.pnl_pct is not None else "unknown"
    apy = f"{p.apy:.2f}% APY" if p.apy is not None else "APY unknown"
    return f"{p.pnl:.2f} USD, {pct}, {apy}"


def _row_cells(p: Position) -> list:
    wallet = "— " if p.protocol == "Unattributed" else f"{p.label} {p.wallet}".strip()
    vault = p.vault if not p.link else f"{p.vault} {p.link}"
    return [
        wallet,
        p.chain,
        p.protocol,
        vault,
        p.asset_type,
        p.deposited_date,
        p.withdrawn,
        "unknown" if p.deposited is None else f"{p.deposited:.2f}",
        _pnl_cell(p),
    ]


def render_report(positions, gaps, anchor, idle, capital_in, capital_out) -> str:
    header = "| " + " | ".join(TABLE_COLUMNS) + " |"
    sep = "|" + "|".join("---" for _ in TABLE_COLUMNS) + "|"
    lines = [header, sep]
    for p in positions:
        lines.append("| " + " | ".join(_row_cells(p)) + " |")
    totals = _totals(positions)
    lines.append("")
    lines.append("Totals")
    partial = " (partial — rows with unknown PnL excluded)" if totals["excluded"] else ""
    lines.append(f"- deposited {_money(totals['deposited'])} USD{partial}")
    lines.append(f"- PnL {_money(totals['pnl'])} USD{partial}")
    lines.append(f"- yield PnL (excludes directional and unattributed) {_money(totals['yield_pnl'])} USD")
    if totals["blended_apy"] is None:
        lines.append("- blended APY unknown")
    else:
        lines.append(f"- blended APY {totals['blended_apy']:.2f}% (dollar-day weighted)")
    if totals["excluded"]:
        lines.append(f"- rows excluded from totals: {totals['excluded']}")
    if anchor is not None:
        lines.append(
            f"- conservation anchor {_money(anchor)} "
            f"(idle {_money(idle)} + capital_out {_money(capital_out)} - capital_in {_money(capital_in)})"
        )
    lines.append("")
    lines.append("Data gaps")
    if not gaps:
        lines.append("- none")
    else:
        for g in gaps:
            lines.append(f"- {g}")
    notes = [(p, n) for p in positions for n in p.notes]
    if notes:
        lines.append("")
        lines.append("Position notes")
        for p, n in notes:
            lines.append(f"- {p.chain} {p.vault}: {n}")
    return "\n".join(lines) + "\n"


def write_csv(positions: list, path: str) -> None:
    with open(path, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(TABLE_COLUMNS)
        for p in positions:
            writer.writerow(_row_cells(p))


# ── CLI ───────────────────────────────────────────────────────────────────────

def _labels_from_args(pairs: list) -> dict:
    out = {}
    for pair in pairs:
        addr, _, name = pair.partition(":")
        out[norm_addr("ethereum", addr) if addr.startswith("0x") else addr] = name or addr[:8]
        out[addr] = name or addr[:8]
    return out


def _load_ledger(path: str) -> list:
    data = json.loads(Path(path).read_text())
    raw_rows = data["rows"] if isinstance(data, dict) else data
    known = {f.name for f in fields(LedgerRow)}
    rows = []
    for d in raw_rows:
        rows.append(LedgerRow(**{k: v for k, v in d.items() if k in known}))
    return rows


def _valuator_from_file(path: str):
    data = json.loads(Path(path).read_text())

    def valuator(wallet, chain, key):
        rec = data.get(f"{wallet}|{chain}|{key}") or data.get(f"{chain}|{key}") or data.get(f"{chain}:{key}")
        if not rec:
            return None
        return Valuation(usd=rec.get("usd"), method=rec.get("method") or "file", stuck=bool(rec.get("stuck")))

    return valuator


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="DeFi history audit (wallet-boundary PnL)")
    p.add_argument("--ledger", action="append", default=[], help="JSON ledger from a previous fetch")
    p.add_argument("--fetch", action="store_true", help="Fetch history from public sources")
    p.add_argument("--evm", action="append", default=[])
    p.add_argument("--ton", action="append", default=[])
    p.add_argument("--sol", action="append", default=[])
    p.add_argument("--label", action="append", default=[], help="address:Name")
    p.add_argument("--now", type=int, default=None, help="unix seconds for open-position APY")
    p.add_argument("--out", default=None, help="CSV path")
    p.add_argument("--valuations", default=None, help="JSON map of current values")
    p.add_argument("--no-cluster", action="store_true")
    p.add_argument("--idle-rpc", type=float, default=None)
    args = p.parse_args(argv)

    registry = load_registry()
    labels = _labels_from_args(args.label)
    rows: list = []
    fetch_notes: list = []
    for path in args.ledger:
        rows.extend(_load_ledger(path))

    if args.fetch:
        client = UrllibClient()
        chains = list(EVM_CHAINS)
        for addr in args.evm:
            fetched = fetch_evm_chains(addr, chains, client, registry)
            for chain, result in fetched.items():
                rows.extend(result.rows)
                fetch_notes.extend(f"{chain} {addr}: {g}" for g in result.gaps)
                if not result.complete:
                    fetch_notes.append(f"{chain} {addr}: history incomplete")
        for addr in args.ton:
            try:
                events = fetch_ton_events(client, addr)
                rows.extend(normalize_ton_events(events, addr, registry))
            except HistoryError as e:
                fetch_notes.append(f"ton {addr}: {e}")
        for addr in args.sol:
            try:
                sigs = fetch_solana_signatures(client, "https://api.mainnet-beta.solana.com", addr)
                for sig in sigs:
                    if sig.get("err"):
                        continue
                    resp = client.post("https://api.mainnet-beta.solana.com", {
                        "jsonrpc": "2.0", "id": 1, "method": "getTransaction",
                        "params": [sig["signature"], {"encoding": "jsonParsed", "maxSupportedTransactionVersion": 0}],
                    })
                    if resp.status != 200 or not isinstance(resp.body, dict):
                        fetch_notes.append(f"solana {sig.get('signature')}: getTransaction failed")
                        continue
                    tx = resp.body.get("result")
                    if not tx:
                        fetch_notes.append(f"solana {sig.get('signature')}: null getTransaction (counted, not skipped)")
                        continue
                    tx["signature"] = sig["signature"]
                    tx["blockTime"] = sig.get("blockTime") or tx.get("blockTime")
                    rows.extend(normalize_solana_tx(tx, addr, registry))
            except HistoryError as e:
                fetch_notes.append(f"solana {addr}: {e}")
        fetch_notes.append(chain_plan("real")["fallback"])

    owned = list(labels) or list({r.wallet for r in rows})
    valuator = _valuator_from_file(args.valuations) if args.valuations else None
    try:
        report = audit(
            rows, registry, now_ts=args.now, valuator=valuator, labels=labels,
            owned=owned, cluster=not args.no_cluster, idle_rpc=args.idle_rpc,
            fetch_notes=fetch_notes,
        )
    except RuntimeError as e:
        print(str(e), file=sys.stderr)
        return 1
    sys.stdout.write(report.text)
    if args.out:
        write_csv(report.positions, args.out)
        print(f"wrote {args.out}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
