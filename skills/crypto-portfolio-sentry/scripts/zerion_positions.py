#!/usr/bin/env python3
"""Zerion cross-check for the live snapshot.

DeBank in the browser is the EVM completeness list. Zerion is the
automated cross-check (it misses Hyperliquid and Lighter). Solana
tokens Zerion leaves unpriced can be filled from Jupiter.

    ZERION_API_KEY=... python3 zerion_positions.py <label> <evm|solana> <address>

The key is an environment variable. It is never written here.
Auth is HTTP Basic: the key is the username and the password is empty.

Pure helpers (union, receipt dedup, Jupiter fill, TON price pick,
Hyperliquid spot-mark indexing) are importable and offline.
"""

from __future__ import annotations

import base64
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

USER_AGENT = "crypto-portfolio-sentry/1.0"
ZERION_BASE = "https://api.zerion.io/v1"
JUPITER_PRICE_URL = "https://lite-api.jup.ag/price/v3"

TYPE_MAP = {
    "wallet": "—",
    "deposit": "Deposit",
    "staked": "Staked",
    "locked": "Locked",
    "loan": "Loan",
    "reward": "Rewards",
    "margin": "Perpetuals",
    "perpetual": "Perpetuals",
    "airdrop": "Rewards",
}

# symbol -> (protocol, type) of the position the receipt already represents.
# Drop the wallet row when that protocol is present; relabel it otherwise.
RECEIPT_TOKENS = {
    "syrupUSDC": ("Maple", "Yield"),
    "syrupUSDT": ("Maple", "Yield"),
    "jUSDC": ("Avantis", "Yield"),
    "fUSDT": ("Fluid", "Yield"),
    "fUSDC": ("Fluid", "Yield"),
    "sUSDe": ("Ethena", "Staked"),
    "stETH": ("Lido", "Staked"),
    "wstETH": ("Lido", "Staked"),
    "xGRAIL": ("Camelot", "Staked"),
}


def union_by_id(first: list, second: list) -> list:
    """Zerion flickers. Two responses, one set, last copy of each id wins."""
    by_id = {}
    for group in (first, second):
        for item in group:
            by_id[item["id"]] = item
    return list(by_id.values())


def solana_mint(attributes: dict) -> str | None:
    for impl in (attributes.get("fungible_info") or {}).get("implementations") or []:
        if impl.get("chain_id") == "solana" and impl.get("address"):
            return impl["address"]
    return None


def rows_from_zerion(positions: list, chain: str, label: str) -> list:
    """Normalize one already-unioned Zerion payload. No network."""
    rows = []
    protocols = set()
    for item in positions:
        attrs = item.get("attributes") or {}
        ptype = attrs.get("position_type") or "wallet"
        info = attrs.get("fungible_info") or {}
        symbol = info.get("symbol") or "?"
        qty = (attrs.get("quantity") or {}).get("float")
        if qty is None:
            continue
        value = attrs.get("value")
        if ptype == "wallet":
            protocol, pool = "Wallet tokens", "—"
        else:
            protocol = attrs.get("protocol") or attrs.get("name") or "Unknown"
            pool = attrs.get("name") or "—"
            protocols.add(protocol.lower())
        row = {
            "wallet": label,
            "protocol": protocol,
            "type": TYPE_MAP.get(ptype, str(ptype).title()),
            "pool": pool,
            "asset": symbol,
            "balance": qty,
            "usd_value": value,
            "note": "",
            "_ptype": ptype,
        }
        if chain == "solana" and (value is None or value == 0) and qty > 0:
            mint = solana_mint(attrs)
            if mint:
                row["_mint"] = mint
        rows.append(row)
    return _dedup_receipts(rows, protocols)


def _dedup_receipts(rows: list, protocols: set) -> list:
    kept = []
    for row in rows:
        ptype = row.pop("_ptype", None)
        mint = row.pop("_mint", None)
        if mint:
            row["_mint"] = mint  # filled by apply_jupiter_prices, then removed
        if ptype == "wallet" and row["asset"] in RECEIPT_TOKENS:
            protocol, type_label = RECEIPT_TOKENS[row["asset"]]
            if protocol.lower() in protocols:
                continue
            row["protocol"] = protocol
            row["type"] = type_label
            row["pool"] = row["asset"]
            row["note"] = _join_note(row["note"], "receipt token")
        kept.append(row)
    return kept


def apply_jupiter_prices(rows: list, prices: dict) -> list:
    """Fill Solana rows Zerion left unpriced. `prices` is mint -> USD."""
    for row in rows:
        mint = row.pop("_mint", None)
        if not mint:
            continue
        price = prices.get(mint)
        if price is None:
            row["note"] = _join_note(row["note"], f"unpriced solana mint {mint}")
            continue
        row["usd_value"] = row["balance"] * float(price)
        row["note"] = _join_note(row["note"], "priced via Jupiter")
    return rows


def parse_jupiter_prices(payload: dict) -> dict:
    """Jupiter lite-api v3 body: {mint: {usdPrice: number}}."""
    out = {}
    for mint, entry in (payload or {}).items():
        if isinstance(entry, dict) and entry.get("usdPrice") is not None:
            out[mint] = float(entry["usdPrice"])
    return out


def pick_ton_price(coffee_price, tonapi_price, threshold: float = 0.05):
    """swap.coffee vs TonAPI. Over `threshold` relative divergence, TonAPI wins.

    Returns (price or None, note). A missing side is not a divergence.
    """
    if coffee_price is None and tonapi_price is None:
        return None, "no TON price"
    if coffee_price is None:
        return float(tonapi_price), "TonAPI price; swap.coffee had none"
    if tonapi_price is None:
        return float(coffee_price), "swap.coffee price; TonAPI had none"
    coffee, ton = float(coffee_price), float(tonapi_price)
    base = abs(ton) if abs(ton) > 1e-12 else abs(coffee)
    if base == 0:
        return 0.0, ""
    if abs(coffee - ton) / base > threshold:
        return ton, f"TonAPI price; swap.coffee diverged {abs(coffee - ton) / base:.1%}"
    return coffee, ""


def hl_spot_marks(meta: dict, ctxs: list) -> dict:
    """Token name -> markPx from spotMetaAndAssetCtxs.

    `ctxs[i]` belongs to the pair whose `index` is i. It does not belong
    to `universe[i]`. Index gaps make a zip assign the wrong market.
    """
    tokens = {t["index"]: t["name"] for t in meta.get("tokens") or []}
    marks = {}
    for pair in meta.get("universe") or []:
        idx = pair.get("index")
        if not isinstance(idx, int) or idx < 0 or idx >= len(ctxs):
            continue
        ctx = ctxs[idx] or {}
        mark = ctx.get("markPx")
        if mark is None:
            continue
        base = (pair.get("tokens") or [None])[0]
        name = tokens.get(base)
        if name:
            marks[name] = float(mark)
    return marks


def _join_note(existing: str, extra: str) -> str:
    if not existing:
        return extra
    if not extra:
        return existing
    return existing + "; " + extra


def _auth_header(api_key: str) -> str:
    token = base64.b64encode(f"{api_key}:".encode()).decode()
    return "Basic " + token


def zerion_url(chain: str, address: str) -> str:
    params = {"currency": "usd", "filter[trash]": "only_non_trash", "sort": "value"}
    if chain == "evm":
        params["filter[positions]"] = "no_filter"
    return f"{ZERION_BASE}/wallets/{address}/positions/?{urllib.parse.urlencode(params)}"


def fetch_positions(label: str, chain: str, address: str, get=None, sleep=time.sleep) -> list:
    """Live Zerion read. `get(url, headers) -> parsed JSON` is injectable."""
    if chain not in ("evm", "solana"):
        raise ValueError("chain must be evm or solana")
    api_key = os.environ.get("ZERION_API_KEY")
    if not api_key:
        raise RuntimeError("ZERION_API_KEY is not set")
    headers = {
        "User-Agent": USER_AGENT,
        "Accept": "application/json",
        "Authorization": _auth_header(api_key),
    }
    url = zerion_url(chain, address)

    def default_get(u, h):
        req = urllib.request.Request(u, headers=h)
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                return json.loads(resp.read().decode())
        except urllib.error.HTTPError as e:
            body = e.read().decode(errors="replace")[:300]
            if e.code in (401, 403):
                raise RuntimeError(f"Zerion auth failed ({e.code}): {body}") from e
            raise

    getter = get or default_get
    first = getter(url, headers)
    sleep(2)
    second = getter(url, headers)
    positions = union_by_id(first.get("data") or [], second.get("data") or [])
    rows = rows_from_zerion(positions, chain, label)
    if chain == "solana":
        mints = [r["_mint"] for r in rows if r.get("_mint")]
        if mints:
            prices = parse_jupiter_prices(_jupiter(mints, getter))
            apply_jupiter_prices(rows, prices)
        else:
            apply_jupiter_prices(rows, {})
    else:
        for row in rows:
            row.pop("_mint", None)
    return rows


def _jupiter(mints: list, getter) -> dict:
    url = JUPITER_PRICE_URL + "?" + urllib.parse.urlencode({"ids": ",".join(mints)})
    try:
        return getter(url, {"User-Agent": USER_AGENT, "Accept": "application/json"})
    except Exception as e:
        print(f"WARN: Jupiter price lookup failed: {e}", file=sys.stderr)
        return {}


def main(argv=None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if len(args) != 3 or args[1] not in ("evm", "solana"):
        print("usage: zerion_positions.py <label> <evm|solana> <address>", file=sys.stderr)
        return 2
    try:
        rows = fetch_positions(args[0], args[1], args[2])
    except RuntimeError as e:
        print(f"STOP: {e}", file=sys.stderr)
        return 1
    print(json.dumps(rows, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
