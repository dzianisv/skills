#!/usr/bin/env python3
"""Position Sentry — live position lister for TON and Solana wallets.

Reproduces the manual checks done 2026-12-04 (verified: every July
snapshot balance matched to the token on TON; SOL/JUP/USDC/jlUSDS
matched to the token on Solana).

Sources, all keyless:
- TON: TonAPI v2, no key.
    GET https://tonapi.io/v2/accounts/{address}
      -> balance in nanoTON (1 TON = 1e9), last_activity.
    GET https://tonapi.io/v2/accounts/{address}/jettons
      -> balances: jetton symbol, raw balance, decimals,
         verification (whitelist / blacklist / none).
  Blacklist jettons are scam dust (FROZEN GRAM etc.) — listed as
  ignored, never valued. LP jettons (USDT-SLP, TON-SLP, DeDust LP,
  Coffee LP) print their balance; their USD value needs a pool
  quote (Storm / DeDust / Coffee) and is n/d here.
  TON price: CoinGecko simple/price ids=the-open-network.
- Solana: public RPC, no key.
    POST https://api.mainnet-beta.solana.com
      {"method": "getBalance", "params": ["<address>"]}
      -> lamports (1 SOL = 1e9).
      {"method": "getTokenAccountsByOwner",
       "params": ["<address>",
                  {"programId": "TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA"},
                  {"encoding": "jsonParsed"}]}
      -> SPL token accounts: mint + uiAmount.
  SOL price: CoinGecko simple/price ids=solana. SPL prices: Jupiter
  price API https://price.jup.ag/v6/price?ids=<mint> (keyless).
  Known mints are resolved to symbols below; unknown mints print
  raw with the first 8 chars, so the agent can look them up.

Known gaps (do not paper over):
- Save (Solend) deposits are NOT in token accounts — the USDC sits
  in the program, visible only via the obligation account. The
  Sheet's obligation id is truncated (97TxAXVm...); resolve the full
  address before scripting this, or cross-check via DeBank.
- fragSOL (July: 39.807133) was not in the Dec 4 token accounts —
  the 0-balance accounts suggest it was sold; confirm via DeBank.
- DeBank profile pages are the USD cross-check for LP tokens.

Usage:
    python3 positions.py --ton <addr> [--ton <addr> ...] \
                         --sol <addr> [--sol <addr> ...]
Addresses come from the command line only, never hardcoded.
"""

import argparse
import json
import sys
import urllib.request

TONAPI = "https://tonapi.io/v2/accounts/{}"
TONAPI_JETTONS = "https://tonapi.io/v2/accounts/{}/jettons"
SOL_RPC = "https://api.mainnet-beta.solana.com"
COINGECKO = ("https://api.coingecko.com/api/v3/simple/price"
             "?ids={}&vs_currencies=usd")
JUP_PRICE = "https://price.jup.ag/v6/price?ids={}"

KNOWN_MINTS = {
    "JUPyiwrYJFskUPiHa7hkeR8VUtAeFoSYbKedZNsDvCN": "JUP",
    "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v": "USDC",
    "j14XLJZSVMcUYpAfajdZRpnfHUpJieZHS4aPektLWvh": "jlUSDS",
    "So11111111111111111111111111111111111111112": "wSOL",
}


def get_json(url):
    req = urllib.request.Request(url, headers={"User-Agent": "position-sentry/1.0"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.load(r)


def post_json(url, payload):
    data = json.dumps(payload).encode()
    req = urllib.request.Request(url, data=data,
                                 headers={"Content-Type": "application/json",
                                          "User-Agent": "position-sentry/1.0"})
    with urllib.request.urlopen(req, timeout=25) as r:
        return json.load(r)


def ton_price():
    try:
        return get_json(COINGECKO.format("the-open-network"))["the-open-network"]["usd"]
    except Exception:
        return None


def sol_price():
    try:
        return get_json(COINGECKO.format("solana"))["solana"]["usd"]
    except Exception:
        return None


def jup_prices(mints):
    if not mints:
        return {}
    try:
        data = get_json(JUP_PRICE.format(",".join(mints)))
        return {m: v["price"] for m, v in data.get("data", {}).items()}
    except Exception:
        return {}


def check_ton(addr, price):
    print(f"TON {addr}")
    try:
        acc = get_json(TONAPI.format(addr))
        bal = acc.get("balance", 0) / 1e9
        usd = f"${bal * price:,.2f}" if price else "n/d"
        print(f"  TON {bal:,.4f} ({usd})")
    except Exception as e:
        print(f"  ACCOUNT ERROR: {e}")
        return
    try:
        jets = get_json(TONAPI_JETTONS.format(addr)).get("balances", [])
    except Exception as e:
        print(f"  JETTONS ERROR: {e}")
        return
    ignored = []
    for b in jets:
        jet = b["jetton"]
        amt = int(b["balance"]) / (10 ** jet["decimals"])
        sym = jet["symbol"]
        if jet.get("verification") == "blacklist" or amt == 0:
            if amt:
                ignored.append(sym)
            continue
        usd = ""
        if sym == "USD₮":
            usd = f" ${amt:,.2f}"
        print(f"  {sym} {amt:,.4f}{usd}")
    if ignored:
        print(f"  ignored scam dust: {', '.join(ignored)}")


def check_sol(addr, price):
    print(f"SOL {addr}")
    try:
        bal = post_json(SOL_RPC, {"jsonrpc": "2.0", "id": 1,
                                   "method": "getBalance",
                                   "params": [addr]})["result"]["value"] / 1e9
        usd = f"${bal * price:,.2f}" if price else "n/d"
        print(f"  SOL {bal:,.6f} ({usd})")
    except Exception as e:
        print(f"  BALANCE ERROR: {e}")
        return
    try:
        accts = post_json(SOL_RPC, {
            "jsonrpc": "2.0", "id": 1,
            "method": "getTokenAccountsByOwner",
            "params": [addr,
                       {"programId": "TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA"},
                       {"encoding": "jsonParsed"}],
        })["result"]["value"]
    except Exception as e:
        print(f"  TOKENS ERROR: {e}")
        return
    mints = [a["account"]["data"]["parsed"]["info"]["mint"] for a in accts]
    prices = jup_prices(mints)
    for a in accts:
        info = a["account"]["data"]["parsed"]["info"]
        amt = info["tokenAmount"]["uiAmount"]
        mint = info["mint"]
        if not amt:
            continue
        sym = KNOWN_MINTS.get(mint, mint[:8] + "…")
        p = prices.get(mint)
        usd = f" ${amt * p:,.2f}" if p else ""
        print(f"  {sym} {amt:,.4f}{usd}")


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--ton", action="append", default=[])
    ap.add_argument("--sol", action="append", default=[])
    args = ap.parse_args()
    if not args.ton and not args.sol:
        ap.error("pass at least one --ton or --sol address")
    failed = 0
    if args.ton:
        price = ton_price()
        for addr in args.ton:
            check_ton(addr, price)
    if args.sol:
        price = sol_price()
        for addr in args.sol:
            check_sol(addr, price)
    return 0


if __name__ == "__main__":
    sys.exit(main())
