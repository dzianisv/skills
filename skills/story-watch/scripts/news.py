#!/usr/bin/env python3
"""Story-watch news surfacer — fetch the watched protocols' news feeds
and print the items that smell like a broken story.

Sources (all keyless, all verified 2026-12-04 by fetching them):
- Google News RSS, one search URL per protocol:
  https://news.google.com/rss/search?q=<query>&hl=en-US&gl=US&ceid=US:en
- CoinTelegraph RSS: https://cointelegraph.com/rss
- Protos RSS: https://protos.com/feed/
  (Protos broke the Maple self-lending and Resolv stories.)
- CoinDesk RSS is NOT used: it answers 429 / Vercel checkpoint to
  scripted fetches. Use browser.search for CoinDesk coverage instead.

The script surfaces candidates; it does NOT judge. An item matches
when its title/description contains an incident word. The agent then
reads the matched items and decides whether the story is broken
(see SKILL.md for the alert / no-alert examples).

Usage:
    python3 news.py [--hours 24]

Prints one line per matching item: [feed] date — title — link.
Exit 0 unless every feed failed.
"""

import argparse
import datetime
import html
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
    "Lybra": "Lybra OR eUSD stablecoin",
}
GENERAL_FEEDS = [
    ("CoinTelegraph", "https://cointelegraph.com/rss"),
    ("Protos", "https://protos.com/feed/"),
]
PROTOCOL_WORDS = ["maple", "syrup", "fluid", "fusdt", "morpho", "ethena",
                  "susde", "lido", "steth", "lybra", "eusd"]
INCIDENT_WORDS = ["hack", "exploit", "default", "depeg", "bad debt",
                  "pause", "paused", "freeze", "frozen", "investigat",
                  "withdraw", "liquidat", "insolven", "breach", "attack",
                  "vulnerab", "halt", "suspend", "shortfall", "loss"]


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "story-watch/1.0"})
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


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--hours", type=int, default=24,
                    help="only items published within this many hours (default 24)")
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
    print(f"{hits} candidate item(s), {failed} feed(s) failed.")
    return 1 if failed == len(feeds) else 0


if __name__ == "__main__":
    sys.exit(main())
