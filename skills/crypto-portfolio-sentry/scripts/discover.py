#!/usr/bin/env python3
"""Discover Morpho vault positions for wallet addresses.

Optional helper, not part of the daily alert. Reuses DefiAlerts'
src/discover.ts approach (Morpho GraphQL `userByAddress`) rewritten
in stdlib-only Python — keyless, no RPC, no web3.

Wallet addresses come from the command line ONLY and are never
stored anywhere: no address is hardcoded in this script or in the
skill. The owner passes his wallets each run.

Usage:
    python3 discover.py <wallet> [<wallet> ...] [--chain 1|8453]

Prints one line per live vault position (assetsUsd > 0):
wallet, chain, vault name, vault address, assets USD.
Exit 0 even when a wallet has no positions; a failed query for one
wallet/chain prints an error and the rest still run.
"""

import argparse
import json
import sys
import urllib.request

MORPHO_GRAPHQL = "https://api.morpho.org/graphql"
CHAINS = {"ethereum": 1, "base": 8453}

QUERY = """
query GetPositions($address: String!, $chainId: Int!) {
  userByAddress(address: $address, chainId: $chainId) {
    vaultPositions {
      vault { address name }
      state { assetsUsd }
    }
  }
}
"""


def fetch_positions(wallet, chain_name, chain_id):
    body = json.dumps({"query": QUERY, "variables": {
        "address": wallet.lower(), "chainId": chain_id}}).encode()
    req = urllib.request.Request(
        MORPHO_GRAPHQL, data=body,
        headers={"Content-Type": "application/json",
                 "User-Agent": "crypto-portfolio-sentry/1.0"})
    with urllib.request.urlopen(req, timeout=20) as r:
        data = json.load(r)
    user = (data.get("data") or {}).get("userByAddress") or {}
    out = []
    for p in user.get("vaultPositions") or []:
        assets = (p.get("state") or {}).get("assetsUsd") or 0
        vault = p.get("vault") or {}
        if assets > 0 and vault.get("address"):
            out.append((chain_name, vault.get("name") or vault["address"],
                        vault["address"], float(assets)))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("wallets", nargs="+", help="wallet addresses to check")
    ap.add_argument("--chain", choices=["ethereum", "base", "all"],
                    default="all", help="which chain(s) to query (default all)")
    args = ap.parse_args()

    chains = ([(args.chain, CHAINS[args.chain])] if args.chain != "all"
              else sorted(CHAINS.items(), key=lambda kv: kv[1]))
    found = 0
    for wallet in args.wallets:
        wallet_found = 0
        for chain_name, chain_id in chains:
            try:
                positions = fetch_positions(wallet, chain_name, chain_id)
            except Exception as e:
                print(f"ERROR {wallet[:10]}.. on {chain_name}: {e}")
                continue
            for cname, vname, vaddr, assets in positions:
                found += 1
                wallet_found += 1
                print(f"{wallet} | {cname} | {vname} | {vaddr} | ${assets:,.2f}")
        if wallet_found == 0:
            print(f"{wallet}: no live Morpho vault positions")
    return 0


if __name__ == "__main__":
    sys.exit(main())
