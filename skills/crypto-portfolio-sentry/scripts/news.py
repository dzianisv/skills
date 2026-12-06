#!/usr/bin/env python3
"""Story-watch news surfacer — fetch the watched protocols' news feeds
and print the items that smell like a broken story.

Sources (all keyless, all verified 2026-12-04 by fetching them):
- Google News RSS, one search URL per protocol:
  https://news.google.com/rss/search?q=<query>&hl=en-US&gl=US&ceid=US:en
- CoinTelegraph RSS: https://cointelegraph.com/rss
- Protos RSS: https://protos.com/feed/
  (Protos broke the Maple self-lending and Resolv stories.)
- DeFiLlama hacks feed: https://api.llama.fi/hacks — every recorded
  DeFi hack (1,388 entries as of 2026-12-04), matched against the
  watched protocols by WHOLE WORD (see PROTOCOL_HACK_WORDS). Reused
  from DefiAlerts' src/news.ts, with the matching fixed: DefiAlerts
  matches substrings, so "Fluidkey", "Superfluid" and "Solido Cash"
  would false-positive for Fluid/Lido. This feed is hack-only — it
  never catches defaults, self-lending, depegs or withdrawal freezes;
  it complements the RSS scan, it does not replace it. The feed has no
  per-hack URL (its `source` field is usually empty), so items link to
  https://defillama.com/hacks.
- CoinDesk RSS is NOT used: it answers 429 / Vercel checkpoint to
  scripted fetches. Use browser.search for CoinDesk coverage instead.

The script surfaces candidates; it does NOT judge. An item matches
when its title/description contains an incident word. The agent then
reads the matched items and decides whether the story is broken
(see SKILL.md for the alert / no-alert examples).

Usage:
    python3 news.py [--hours 720]

Prints one line per matching item: [feed] date — title — link.
Exit 0 unless every feed failed.
"""

import argparse
import datetime
import html
import json
import re
import sys
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

# (feed name, url, already protocol-targeted?)
GOOGLE_NEWS = "https://news.google.com/rss/search?q={q}&hl=en-US&gl=US&ceid=US:en"
PROTOCOL_QUERIES = {
    "Maple": "Maple Finance OR syrupUSDC",
    "Fluid": "Fluid protocol OR fUSDT OR Fluid DEX",
    "Morpho": "Morpho DeFi OR Morpho Labs",
    "Ethena": "Ethena OR sUSDe",
    "Lido": "Lido stETH OR Lido Finance",
    # Reserve Protocol, not Lybra: the owner's eUSD is Reserve
    # Electronic Dollar (Lybra eUSD is a different token, balance 0).
    "Reserve": "Reserve Protocol OR eUSD stablecoin",
    # Added Dec 7, 2026 audit: these held protocols had NO news
    # feed at all — only the original six were scanned.
    "Hyperliquid": "Hyperliquid HLP OR Hyperliquid vault",
    "Solend": "Solend OR Save finance Solana lending",
    "Storm": "Storm Trade TON OR Storm vault SLP",
    "DeDust": "DeDust DEX TON",
    "Veranta": "Veranta OR Avantis junior tranche jUSDC",
    "AsterDEX": "AsterDEX OR Aster DEX",
    "Lighter": "Lighter DEX perps",
    "Fragmetric": "Fragmetric fragSOL",
}
GENERAL_FEEDS = [
    ("CoinTelegraph", "https://cointelegraph.com/rss"),
    ("Protos", "https://protos.com/feed/"),
]
PROTOCOL_WORDS = ["maple", "syrup", "fluid", "fusdt", "morpho", "ethena",
                  "susde", "lido", "steth", "reserve", "eusd",
                  "hyperliquid", "solend", "dedust", "veranta",
                  "asterdex", "fragmetric", "fragsol"]
INCIDENT_WORDS = ["hack", "exploit", "default", "depeg", "bad debt",
                  "pause", "paused", "freeze", "frozen", "investigat",
                  "withdraw", "liquidat", "insolven", "breach", "attack",
                  "vulnerab", "halt", "suspend", "shortfall", "loss"]

HACKS_URL = "https://api.llama.fi/hacks"
HACKS_LIST_URL = "https://defillama.com/hacks"
# Whole-word aliases per protocol for the hacks feed. Deliberately
# whole-word, not substring: the feed's names include "Fluidkey",
# "Superfluid" and "Solido Cash", which are NOT Fluid / Lido.
PROTOCOL_HACK_WORDS = {
    "Maple": {"maple", "syrupusdc"},
    "Fluid": {"fluid", "fusdt"},
    "Morpho": {"morpho"},
    "Ethena": {"ethena", "susde", "usde"},
    "Lido": {"lido", "steth", "wsteth"},
    "Reserve": {"reserve", "eusd"},
    # Distinctive names only: "storm"/"lighter"/"save"/"aster"
    # alone are generic words and would false-positive the
    # general feeds; the hacks feed names protocols, so the
    # distinctive forms below are safe there.
    "Hyperliquid": {"hyperliquid", "hlp"},
    "Solend": {"solend"},
    "DeDust": {"dedust"},
    "Veranta": {"veranta", "avantis"},
    "AsterDEX": {"asterdex"},
    "Fragmetric": {"fragmetric", "fragsol"},
}


def fetch_json(url):
    req = urllib.request.Request(url, headers={"User-Agent": "crypto-portfolio-sentry/1.0"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.load(r)


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "crypto-portfolio-sentry/1.0"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return r.read()


def parse_rss(data):
    root = ET.fromstring(data)
    out = []
    for item in root.iter("item"):
        title = (item.findtext("title") or "").strip()
        desc = (item.findtext("description") or "").strip()
        link = (item.findtext("link") or "").strip()
        pub = (item.findtext("pubDate") or "").strip()
        out.append((title, desc, link, pub))
    return out


def pub_within(pub, hours):
    if not pub:
        return True
    for fmt in ("%a, %d %b %Y %H:%M:%S %Z", "%a, %d %b %Y %H:%M:%S %z"):
        try:
            dt = datetime.datetime.strptime(pub, fmt)
            break
        except ValueError:
            continue
    else:
        return True
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=datetime.timezone.utc)
    age = datetime.datetime.now(datetime.timezone.utc) - dt
    return age <= datetime.timedelta(hours=hours)


def hack_matches(text):
    """Protocols whose whole-word alias appears in text (name/description)."""
    words = set(re.findall(r"[a-z0-9]+", text.lower()))
    return [p for p, aliases in PROTOCOL_HACK_WORDS.items() if words & aliases]


def fetch_hacks(hours):
    """DeFiLlama hacks from the last `hours` hours, matched to watched
    protocols. Returns (items, error-or-None). Each item:
    (date string, title, link)."""
    try:
        hacks = fetch_json(HACKS_URL)
    except Exception as e:
        return [], str(e)
    cutoff = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(hours=hours)
    out = []
    for h in hacks:
        try:
            ts = float(h.get("date") or 0)
        except (TypeError, ValueError):
            continue
        if ts <= 0:
            continue
        when = datetime.datetime.fromtimestamp(ts, datetime.timezone.utc)
        if when < cutoff:
            continue
        # Name only, on purpose: descriptions mention watched protocols
        # in passing ("similar to the Lido incident", "stETH was among
        # the assets"), which false-positives on other protocols' hacks.
        matched = hack_matches(h.get("name", ""))
        if not matched:
            continue
        amount = h.get("amount")
        amount_s = f"${amount / 1e6:.2f}M lost" if amount else "amount unknown"
        chains = ", ".join(h.get("chain") or [])
        out.append((when.strftime("%a, %d %b %Y %H:%M UTC"),
                    f"Hack: {h.get('name', '?')} — {amount_s}"
                    + (f" — [{chains}]" if chains else "")
                    + f" (matches: {', '.join(matched)})",
                    HACKS_LIST_URL))
    return out, None


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--hours", type=int, default=720,
                    help="only items published within this many hours (default 720 = 30 days)")
    args = ap.parse_args()

    feeds = [(f"GoogleNews:{name}",
              GOOGLE_NEWS.format(q=urllib.parse.quote(q)), True)
             for name, q in PROTOCOL_QUERIES.items()]
    feeds += [(name, url, False) for name, url in GENERAL_FEEDS]

    hits = 0
    failed = 0
    for name, url, targeted in feeds:
        try:
            items = parse_rss(fetch(url))
        except Exception as e:
            print(f"FEED ERROR {name}: {e}")
            failed += 1
            continue
        for title, desc, link, pub in items:
            text = f"{title} {desc}".lower()
            if not any(w in text for w in INCIDENT_WORDS):
                continue
            if not targeted and not any(w in text for w in PROTOCOL_WORDS):
                continue
            if not pub_within(pub, args.hours):
                continue
            hits += 1
            print(f"[{name}] {pub} — {html.unescape(title)} — {link}")
    # DeFiLlama hacks feed (reused from DefiAlerts src/news.ts, whole-word match).
    hack_items, hack_err = fetch_hacks(args.hours)
    if hack_err is not None:
        print(f"FEED ERROR DeFiLlamaHacks: {hack_err}")
        failed += 1
    for pub, title, link in hack_items:
        hits += 1
        print(f"[DeFiLlamaHacks] {pub} — {title} — {link}")
    print(f"{hits} candidate item(s), {failed} feed(s) failed.")
    return 1 if failed == len(feeds) + 1 else 0


if __name__ == "__main__":
    sys.exit(main())
