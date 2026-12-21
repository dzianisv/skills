#!/usr/bin/env python3
"""Position Sentry — daily broken-story check for DeFi yield positions.

A position's "story" is the claim its yield rests on: the stablecoin
stays pegged, the vault's share price only goes up, the lender's
collateral covers the loans. When that claim breaks (depeg, bad debt,
default, hack, withdrawal freeze), the yield is not worth the risk.
This script checks the quantitative half every day; the news scan
(live headlines per protocol) is the agent's half in the cron body.

Quantitative checks, all keyless:

1. CoinGecko simple/price (no key):
   GET https://api.coingecko.com/api/v3/simple/price
       ?ids=syrupusdc,ethena-staked-usde,lido-staked-ether,ethereum,usd-coin,tether,electronic-usd
       &vs_currencies=usd
   - USDC / USDT outside [0.98, 1.02] -> ALERT (depeg).
   - syrupUSDC / sUSDe down >2% vs yesterday's stored price -> ALERT
     (NAV impairment; these tokens only go up when healthy).
   - stETH/ETH ratio < 0.98 -> ALERT (stETH depeg; the USD price of
     stETH is meaningless alone because ETH moves). CoinGecko
     sometimes drops an id from the response; the ratio then falls
     back to DeFiLlama prices by contract (stETH
     0xae7ab96520DE3A18E5e111B5EaAb095312D7fE84, WETH
     0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2):
     GET https://coins.llama.fi/prices/current/ethereum:<steth>,ethereum:<weth>
   - eUSD is Reserve Protocol Electronic Dollar (CoinGecko
     "electronic-usd"; the "eusd" id is an unrelated microcap —
     never use it; it once printed $0.00001 and faked a depeg).
     Outside $0.98-$1.02 -> ALERT (depeg), same band as USDC/USDT.
     Its contract on Base is
     0xCfA3Ef56d303AE4fAabA0592388F19d7C3399FB4 and the unified lister
     (scripts/positions.py) reads its balance via eth_call.
     (Lybra eUSD is a different token — never confuse them.)

2. Morpho vault share price (REST, keyless). GraphQL
   (api.morpho.org/graphql) is deprecated and retires 2027-01-31;
   the v1 lookup also misses v2 vaults. Live reads:
     GET https://api.morpho.org/v0/vaults-v1/{chain_id}:{address}/state
     GET https://api.morpho.org/v1/vaults-v2/{chain_id}:{address}/state
   share price = share_price_ray / 1e27.
   Down >1% vs yesterday -> ALERT (vault took bad debt / a haircut).
   A position's own size is never alerted on: withdrawals are the
   owner's action, only the share price is protocol-side.

3. Morpho vault market utilization (REST allocations + Blue market
   state — threshold 0.90, reused from DefiAlerts worker/checks.py).
   Printed, never alerted: high utilization is normal in a busy
   lending market — it means withdrawals may queue, not that money
   is lost. The printout is the signal: if max utilization stays
   >0.95 for days, the owner checks the withdrawal queue manually.

4. Hyperliquid HLP vault equity (keyless; --hlp WALLET:VAULT, repeatable):
   POST https://api.hyperliquid.xyz/info
   {"type": "userVaultEquities", "user": "<wallet>"}
   -> find the vault address -> equity in USDC.
   Down >2% vs yesterday -> ALERT (vault took losses; HLP is the
   counterparty to liquidations and market-making, so a bad day
   for the vault is a story break for the depositor).
   APR comes from POST {"type": "vaultDetails", "vaultAddress": "<vault>"}
   and is PRINTED only, never alerted — APR moves with market
   conditions, it is not a break. Wallet and vault addresses come
   from the command line only and are never hardcoded.
   A failed HLP fetch is non-fatal (HLP ERROR, baseline untouched).

The script is the only alerter for the quantitative half. On ALERT it
sends a Telegram message itself, using the notifier configured in the
state file:

    {"chat_id": "<telegram chat id>", "notify_cmd": ["python3", "/path/to/send_message.py"]}

notify_cmd is any command that sends a message when called as
<cmd> <chat_id> <text>. No token or chat id lives in this script.
With no chat_id or no notify_cmd, an alert prints TELEGRAM PENDING
and nothing is sent.

Usage:
    python3 watch.py [--state PATH] [--test-notify] [--hlp WALLET:VAULT]
                     [--morpho CHAIN:VAULT]

Prints status lines, and ALERT lines when a check fires.
State defaults to ~/.cache/crypto-portfolio-sentry/state.json.
--test-notify sends a test message through the configured notifier.
--hlp WALLET:VAULT checks one Hyperliquid vault's equity for one
wallet (repeatable; addresses from the command line only).

Exit 0 on a good CoinGecko read (even with alerts), 1 if the price
fetch fails. A failed fetch never touches the state, so it cannot
fake a baseline. A failed Morpho or HLP fetch is non-fatal: it prints
MORPHO/HLP ERROR and the price checks still stand.
"""

import argparse
import json
import os
import subprocess
import sys
import urllib.request

COINGECKO_URL = (
    "https://api.coingecko.com/api/v3/simple/price"
    "?ids=syrupusdc,ethena-staked-usde,lido-staked-ether,ethereum,"
    "usd-coin,tether,electronic-usd&vs_currencies=usd"
)
DEFILLAMA_URL = (
    "https://coins.llama.fi/prices/current/"
    "ethereum:0xae7ab96520DE3A18E5e111B5EaAb095312D7fE84,"  # stETH
    "ethereum:0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2"   # WETH
)
MORPHO_API = "https://api.morpho.org"
# Default watched vault (public protocol contract, not a user wallet).
# Override or add vaults with --morpho CHAIN:VAULT.
DEFAULT_MORPHO = "8453:0x23479229e52Ab6aaD312D0B03DF9F33B46753B5e"
HYPERLIQUID_INFO = "https://api.hyperliquid.xyz/info"
DEFAULT_STATE = os.path.expanduser("~/.cache/crypto-portfolio-sentry/state.json")

PEG_BAND = (0.98, 1.02)
NAV_DROP = 0.02      # syrupUSDC / sUSDe day-over-day
STETH_RATIO_FLOOR = 0.98
VAULT_DROP = 0.01    # Morpho share price day-over-day
HLP_DROP = 0.02      # Hyperliquid vault equity day-over-day
UTILIZATION_WATCH = 0.90  # DefiAlerts threshold; printed, never alerted

# (state key, coingecko id, label, kind) — kind: peg | nav | ratio
CHECKS = [
    ("usdc", "usd-coin", "USDC", "peg"),
    ("usdt", "tether", "USDT", "peg"),
    ("eusd", "electronic-usd", "eUSD (Reserve)", "peg"),
    ("syrupusdc", "syrupusdc", "syrupUSDC (Maple)", "nav"),
    ("susde", "ethena-staked-usde", "sUSDe (Ethena)", "nav"),
    ("steth", "lido-staked-ether", "stETH (Lido)", "ratio"),
]


def fetch_json(url, data=None):
    headers = {"User-Agent": "crypto-portfolio-sentry/1.0", "Content-Type": "application/json"}
    body = json.dumps(data).encode() if data is not None else None
    req = urllib.request.Request(url, data=body, headers=headers)
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.load(r)


def load_state(path):
    try:
        with open(path) as f:
            s = json.load(f)
    except (FileNotFoundError, ValueError):
        s = {}
    if not isinstance(s, dict):
        s = {}
    s.setdefault("prices", {})
    s.setdefault("morpho_share_price", None)
    s.setdefault("morpho_max_utilization", None)
    s.setdefault("hlp_baseline", {})
    s.setdefault("alerted", {})
    # A foreign/corrupt state file (e.g. another monitor's state,
    # where "alerted" is a bool) must not crash the alerter —
    # reset wrong-typed fields to their defaults (Dec 7, 2026).
    for k in ("prices", "hlp_baseline", "alerted"):
        if not isinstance(s[k], dict):
            s[k] = {}
    return s


def save_state(path, state):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(state, f, indent=2)
    os.replace(tmp, path)


def notify(state, text):
    """Send text via the configured notifier. Returns a status line."""
    chat_id = state.get("chat_id")
    cmd = state.get("notify_cmd")
    if not chat_id:
        return "TELEGRAM PENDING: no chat_id in state file"
    if not cmd:
        return "TELEGRAM PENDING: no notify_cmd in state file"
    try:
        r = subprocess.run(
            list(cmd) + [str(chat_id), text],
            capture_output=True, text=True, timeout=60,
        )
    except Exception as e:
        return f"NOTIFY FAILED: {e}"
    if r.returncode != 0:
        return f"NOTIFY FAILED: {r.stderr.strip() or r.stdout.strip()}"
    return f"SENT: {r.stdout.strip()}"


def _morpho_get(path):
    return fetch_json(MORPHO_API + path)


def morpho_vault(chain, vault):
    """(share price, withdrawable, version, [(label, utilization), ...]).

    Tries Vault V1 REST first, then Vault V2. GraphQL is not used.
    Utilization = total_borrow_assets / total_supply_assets per
    allocated Blue market. Idle/zero-supply markets are skipped.
    """
    selector = f"{chain}:{vault}"
    version = "v1"
    try:
        st = _morpho_get(f"/v0/vaults-v1/{selector}/state")["data"]
    except Exception:
        st = _morpho_get(f"/v1/vaults-v2/{selector}/state")["data"]
        version = "v2"
    ray = st.get("share_price_ray")
    if ray is not None:
        share = float(ray) / 1e27
    else:
        assets = float(st["total_assets"])
        supply = float(st["total_supply"])
        share = assets / supply if supply else None
    withdrawable = st.get("withdrawable_assets")
    utils = []
    if version == "v1":
        try:
            alloc = _morpho_get(f"/v0/vaults-v1/{selector}/allocations")
            rows = (alloc.get("data") or {}).get("allocations") or []
        except Exception:
            rows = []
        for a in rows:
            mid = a.get("market_id")
            if not mid:
                continue
            try:
                mst = _morpho_get(
                    f"/v0/blue/markets/{chain}:{mid}/state")["data"]
                supply = float(mst.get("total_supply_assets") or 0)
                borrow = float(mst.get("total_borrow_assets") or 0)
            except Exception:
                continue
            if supply <= 0:
                continue
            label = mid[:10]
            try:
                meta = _morpho_get(
                    f"/v0/blue/markets/{chain}:{mid}")["data"]
                coll = meta.get("collateral_token") or ""
                if coll:
                    label = coll[:10]
            except Exception:
                pass
            utils.append((label, borrow / supply))
    return share, withdrawable, version, utils


def hlp_equity(wallet, vault):
    """(equity in USDC, APR as a fraction, vault name) for one wallet.

    userVaultEquities lists every vault the wallet is in; vaultDetails
    gives the vault's name and current APR. Both keyless.
    """
    eqs = fetch_json(HYPERLIQUID_INFO,
                     {"type": "userVaultEquities", "user": wallet})
    equity = None
    for v in eqs or []:
        if str(v.get("vaultAddress", "")).lower() == vault.lower():
            equity = float(v.get("equity", 0))
            break
    if equity is None:
        raise ValueError(f"wallet {wallet} holds no equity in vault {vault}")
    det = fetch_json(HYPERLIQUID_INFO,
                     {"type": "vaultDetails", "vaultAddress": vault})
    return equity, float(det.get("apr", 0) or 0), det.get("name") or vault


def alert(state, key, text):
    """Fire once per episode: print + notify, set the flag."""
    if state["alerted"].get(key):
        print(f"ALERT (already sent, still breached): {text}")
        return
    state["alerted"][key] = True
    print(f"ALERT: {text}")
    print(notify(state, f"CRYPTO WATCH ALERT: {text}"))


def clear(state, key):
    state["alerted"].pop(key, None)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--state", default=DEFAULT_STATE)
    ap.add_argument("--test-notify", action="store_true",
                    help="send a test message through the configured notifier")
    ap.add_argument("--hlp", action="append", default=[],
                    metavar="WALLET:VAULT",
                    help="check one Hyperliquid vault's equity for one "
                         "wallet (repeatable)")
    ap.add_argument("--morpho", action="append", default=[],
                    metavar="CHAIN:VAULT",
                    help="Morpho vault to watch, chain id and address "
                         "(repeatable; default: the documented USDC vault)")
    args = ap.parse_args()

    try:
        prices = fetch_json(COINGECKO_URL)
    except Exception as e:
        print(f"ERROR: could not fetch prices: {e}")
        return 1

    def price(cid):
        try:
            return float(prices[cid]["usd"])
        except (KeyError, TypeError, ValueError):
            return None

    state = load_state(args.state)
    prev = state["prices"]

    # --- peg checks (no baseline needed) ---
    for key, cid, label, kind in CHECKS:
        if kind != "peg":
            continue
        p = price(cid)
        if p is None:
            print(f"{label}: no price returned, skipped")
            continue
        if p < PEG_BAND[0] or p > PEG_BAND[1]:
            alert(state, f"peg-{key}",
                  f"{label} DEPEG: ${p:.4f} (outside $0.98-$1.02).")
        else:
            clear(state, f"peg-{key}")
            print(f"{label}: ${p:.4f} OK")

    # --- NAV checks (need yesterday's baseline) ---
    for key, cid, label, kind in CHECKS:
        if kind != "nav":
            continue
        p = price(cid)
        if p is None:
            print(f"{label}: no price returned, skipped")
            continue
        old = prev.get(key)
        if old is None:
            print(f"{label}: ${p:.4f} (baseline stored, no day-over-day yet)")
        else:
            chg = p / old - 1
            if chg < -NAV_DROP:
                alert(state, f"nav-{key}",
                      f"{label} NAV DOWN {chg*100:.1f}% in a day "
                      f"(${old:.4f} -> ${p:.4f}) — possible impairment.")
            else:
                clear(state, f"nav-{key}")
                print(f"{label}: ${p:.4f} ({chg*100:+.2f}% vs yesterday) OK")

    # --- stETH/ETH ratio (DeFiLlama fallback if CoinGecko drops an id) ---
    steth, eth = price("lido-staked-ether"), price("ethereum")
    if steth is None or not eth:
        try:
            dl = fetch_json(DEFILLAMA_URL)["coins"]
            steth = dl["ethereum:0xae7ab96520DE3A18E5e111B5EaAb095312D7fE84"]["price"]
            eth = dl["ethereum:0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2"]["price"]
            print("stETH/ETH via DeFiLlama fallback")
        except Exception as e:
            print(f"stETH/ETH ratio: price missing, skipped ({e})")
            steth, eth = None, None
    if steth is not None and eth:
        ratio = steth / eth
        if ratio < STETH_RATIO_FLOOR:
            alert(state, "ratio-steth",
                  f"stETH/ETH ratio {ratio:.4f} (below 0.98) — stETH depeg.")
        else:
            clear(state, "ratio-steth")
            print(f"stETH/ETH ratio: {ratio:.4f} OK")
    else:
        print("stETH/ETH ratio: price missing, skipped")

    # --- Morpho vault share price (non-fatal) + utilization ---
    morpho_specs = args.morpho or [DEFAULT_MORPHO]
    state.setdefault("morpho_share_prices", {})
    if not isinstance(state.get("morpho_share_prices"), dict):
        state["morpho_share_prices"] = {}
    for spec in morpho_specs:
        try:
            chain_s, vault = spec.split(":", 1)
            chain = int(chain_s)
        except ValueError:
            print(f"MORPHO ERROR: bad --morpho spec {spec!r}, want CHAIN:VAULT")
            continue
        key = f"{chain}:{vault.lower()}"
        try:
            sp, withdrawable, version, utils = morpho_vault(chain, vault)
            old_sp = state["morpho_share_prices"].get(key)
            default_key = (DEFAULT_MORPHO.split(":", 1)[0] + ":"
                           + DEFAULT_MORPHO.split(":", 1)[1].lower())
            if old_sp is None and key == default_key:
                old_sp = state.get("morpho_share_price")
            tag = f"Morpho {version} {vault[:10]}…"
            if sp is None:
                print(f"{tag}: share price missing, skipped")
                continue
            if old_sp is None:
                print(f"{tag} share price: {sp:.4f} (baseline stored)")
            else:
                chg = sp / old_sp - 1
                if chg < -VAULT_DROP:
                    alert(state, f"vault-morpho-{key}",
                          f"{tag} share price DOWN {chg*100:.1f}% in a day "
                          f"({old_sp:.4f} -> {sp:.4f}) — vault may have taken bad debt.")
                else:
                    clear(state, f"vault-morpho-{key}")
                    print(f"{tag} share price: {sp:.4f} ({chg*100:+.2f}%) OK")
            if withdrawable is not None and str(withdrawable) == "0":
                print(f"{tag} withdrawable_assets 0 — no instant redeem")
            state["morpho_share_prices"][key] = sp
            if key == default_key:
                state["morpho_share_price"] = sp
            if utils:
                top = max(utils, key=lambda t: t[1])
                detail = ", ".join(f"{s} {u*100:.1f}%" for s, u in sorted(utils))
                prev_max = state.get("morpho_max_utilization")
                trend = (f" (was {prev_max*100:.1f}%)" if prev_max is not None else "")
                print(f"Morpho utilization: max {top[1]*100:.1f}% ({top[0]}){trend} — {detail}")
                if top[1] > UTILIZATION_WATCH:
                    print(f"UTILIZATION HIGH: {top[0]} market at {top[1]*100:.1f}% "
                          "(>90%) — withdrawals from that market may queue; "
                          "watch only, not an alert.")
                state["morpho_max_utilization"] = top[1]
            else:
                print(f"{tag} utilization: no market data returned")
        except Exception as e:
            print(f"MORPHO ERROR: {spec}: {e} "
                  "(REST v1 /v0/vaults-v1/.../state, v2 /v1/vaults-v2/.../state)")

    # --- Hyperliquid HLP vault equity (non-fatal) + APR print ---
    for spec in args.hlp:
        try:
            wallet, vault = spec.split(":", 1)
        except ValueError:
            print(f"HLP ERROR: bad --hlp spec {spec!r}, want WALLET:VAULT")
            continue
        key = vault.lower()
        try:
            equity, apr, name = hlp_equity(wallet, vault)
        except Exception as e:
            print(f"HLP ERROR: {vault}: {e} (baseline untouched)")
            continue
        old = state["hlp_baseline"].get(key)
        if old is None:
            print(f"HLP {name}: equity ${equity:,.2f}, APR {apr*100:.2f}% "
                  "(baseline stored, no day-over-day yet)")
        else:
            chg = equity / old - 1
            if chg < -HLP_DROP:
                alert(state, f"hlp-{key}",
                      f"HLP {name} equity DOWN {chg*100:.1f}% in a day "
                      f"(${old:,.2f} -> ${equity:,.2f}) — vault took losses.")
            else:
                clear(state, f"hlp-{key}")
                print(f"HLP {name}: equity ${equity:,.2f} ({chg*100:+.2f}%) OK, "
                      f"APR {apr*100:.2f}% (print only)")
        state["hlp_baseline"][key] = equity

    # Store today's prices as tomorrow's baseline.
    for key, cid, _label, _kind in CHECKS:
        p = price(cid)
        if p is not None:
            state["prices"][key] = p

    if args.test_notify:
        print(notify(state, "Test: crypto watch is running. All peg/NAV checks report OK."))

    save_state(args.state, state)
    return 0


if __name__ == "__main__":
    sys.exit(main())
