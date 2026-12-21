#!/usr/bin/env python3
"""Discover Morpho vault positions for wallet addresses.

Optional helper, not part of the daily alert. Uses Morpho REST
(keyless). GraphQL is deprecated (removal 2027-01-31) and the v1
lookup misses Vault V2 positions — this script queries both:

    GET /v0/vaults-v1/users/{user}/positions
    GET /v0/vaults-v2/users/{user}/positions

Wallet addresses come from the command line ONLY and are never
stored anywhere.

Usage:
    python3 discover.py <wallet> [<wallet> ...] [--chain 1|8453|all]

Prints one line per live vault position:
wallet, version, chain, vault address, shares, assets.
Exit 0 even when a wallet has no positions; a failed query for one
wallet/version prints an error and the rest still run.
"""

import argparse
import json
import sys
import urllib.parse
import urllib.request

MORPHO_API = "https://api.morpho.org"
CHAINS = {"ethereum": 1, "base": 8453}
VERSIONS = (
    ("v1", "/v0/vaults-v1/users/{user}/positions"),
    ("v2", "/v0/vaults-v2/users/{user}/positions"),
)


def fetch_json(url):
    req = urllib.request.Request(
        url, headers={"User-Agent": "crypto-portfolio-sentry/1.0",
                      "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.load(r)


def fetch_positions(wallet, chain_id=None):
    out = []
    for version, path in VERSIONS:
        params = {"limit": "100", "active_only": "true"}
        if chain_id is not None:
            params["chain_ids"] = str(chain_id)
        cursor = None
        while True:
            q = dict(params)
            if cursor:
                q["cursor"] = cursor
            url = (MORPHO_API + path.format(user=wallet) + "?"
                   + urllib.parse.urlencode(q))
            data = fetch_json(url)
            for row in data.get("data") or []:
                shares = float(row.get("shares") or 0)
                if shares <= 0:
                    continue
                out.append((
                    version,
                    row.get("chain_id"),
                    row.get("vault_address"),
                    shares,
                    row.get("assets"),
                ))
            cursor = data.get("cursor")
            if not cursor:
                break
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("wallets", nargs="+", help="wallet addresses to check")
    ap.add_argument("--chain", choices=["ethereum", "base", "all"],
                    default="all", help="which chain(s) to query (default all)")
    args = ap.parse_args()

    chain_id = None if args.chain == "all" else CHAINS[args.chain]
    for wallet in args.wallets:
        try:
            positions = fetch_positions(wallet, chain_id)
        except Exception as e:
            print(f"ERROR {wallet[:10]}..: {e}")
            continue
        if not positions:
            print(f"{wallet}: no live Morpho vault positions")
            continue
        for version, cid, vault, shares, assets in positions:
            print(f"{wallet} | {version} | chain {cid} | {vault} | "
                  f"shares {shares:.6g} | assets {assets}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
