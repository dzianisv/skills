---
name: "tesla-model-y-hunt"
description: "Daily hunt for a used Tesla Model Y Long Range AWD with HW4, any interior, max ~12k miles per year of age, under $30k. Battery must cover South Lake Tahoe → SF (~190 mi). FULLY DELEGATED by Den 2026-12-18: verification asks auto-send and negotiation is authorized within the $30k landed cap; only the final purchase commitment and any payment/deposit escalate to Den."
---

# Tesla Model Y Hunt

Target: **Tesla Model Y Long Range AWD, Autopilot Hardware 4 (HW4), any interior** (white-interior preference dropped by Den 2026-12-18; black is fine).

## Why these specs
- South Lake Tahoe → San Francisco is ~190 miles via US-50. The Long Range (330 mi EPA
  on 2023+) covers it year-round with margin; the Standard Range (~260 mi EPA) is too
  tight in winter with elevation and cold. Long Range only.
- HW4 = AI4 Autopilot computer. Model Y got HW4 starting ~May/June 2023 (Fremont).
  2024+ Model Y is guaranteed HW4. A 2023 needs verification.

## Hard filters (all must pass)
- Year: 2023+ (Den 2026-12-15). 2024+ = HW4 guaranteed. 2023 acceptable ONLY with HW4 verification:
  driver door-jamb build date ≥ 06/23, or seller photo of Controls > Software >
  Additional Vehicle Information confirming HW4.
- Trim: Long Range AWD. Not Standard Range. (Performance acceptable only if priced
  under cap — its range is lower; flag it.)
- Interior: any color (Den 2026-12-18).
- Mileage: max ~12,000 miles per year of the car's age (Den 2026-12-18, psychological ceiling; e.g. a 2023 car ≤ ~36k mi in 2026, a 2024 ≤ ~24k). This supersedes the earlier <60k cap. Rationale (Den 2026-12-18): buy used for the 30-50% discount, not a completely exhausted car.
- Price: < $30,000 hard cap.
- Title: clean title only — exclude salvage / rebuilt / branded.
- PRIVATE PARTY FIRST (user 2026-10-14): prioritize private sellers on every source —
  usually cheaper, and as an NV resident he pays NO sales tax on private-party vehicle
  purchases. Use each site's private-seller filter where available. Pursue dealer cars
  only when no private-party option exists.

## Search areas (priority order)
1. SF Bay Area — lat 37.7749, lng -122.4194, radius 60 mi
2. Sacramento — lat 38.5816, lng -121.4944, radius 50 mi
3. South Lake Tahoe + Reno NV — lat 38.9399, lng -119.9772 / 39.5296, -119.8138, radius 60/50 mi
4. Los Angeles — lat 34.0522, lng -118.2437, radius 60 mi (secondary)

## Sources and how to search
1. **Tesla.com used inventory** (tesla.com/inventory/used/my) — filter Model Y, Long Range,
   max price $30,000. Tesla listings show exact specs.
2. **AutoTempest** (autotempest.com) — nationwide meta-search, catches aggregator gaps.
3. **AutoTrader / CarGurus / Edmunds / Carfax** — 2023+ Model Y, Long Range, <$30k, ≤12k mi/year of age.
4. **Facebook Marketplace** via facebook-cli + **Craigslist** by-owner (sfbay, sacramento,
   reno) + OfferUp — private sellers.

## Outreach rules — verification asks AUTO-SEND (user 2026-12-18)
- AUTO-ASK, NO PER-CAR APPROVAL (user 2026-12-18, "message and ask about
  autopilot / update skills to do that automatically"): when a candidate passes
  price + mileage + trim but HW4 or title status is UNSTATED and a contact
  channel exists, send the verification ask AUTOMATICALLY in the same run — do
  not present it as an option or wait for a go-ahead. Ask for: (1) a photo of
  Controls > Software > Additional Vehicle Information showing the Autopilot
  computer (HW4 / "Full self-driving computer"), or the door-jamb build date;
  (2) clean title in hand? any accidents or liens? An implausibly low price is
  a reason TO ask, not to skip — asking is how it gets verified or exposed.
- SCAM GUARD: the ask is verification only. Never send money, deposits, or gift
  cards; never follow off-platform payment/inventory links the seller pushes;
  if the seller demands a deposit or moves the conversation off-platform to a
  payment site, stop, mark the candidate SCAM-SUSPECT in seen.json, and report
  it once.
- FULL DELEGATION — NEGOTIATION AUTHORIZED (Den 2026-12-18, "delegate this
  fully to you to find a car for me"): on a VERIFIED car (HW4 + clean title
  proven), negotiate autonomously up to a $30,000 LANDED total (price +
  shipping + dealer tax/fees; private-party NV purchase = no sales tax).
  Nationwide scope: a verified car anywhere in the US counts if it lands
  under the cap. Work the thread to an agreed price, then escalate to Den
  with the full package for his go/no-go and payment. Never send a deposit
  or payment, never sign anything, without Den's explicit go.
- Record each contact in `~/workspace/goals/tesla-model-y/hidden_files/contacted.json`.
  Never send a second FIRST-contact about the same listing.
- For each qualifying candidate, record: price, mileage, year, HW4 status
  (confirmed / needs verification), interior color, location, URL, VIN, seller type.
- Dedupe in `~/workspace/goals/tesla-model-y/hidden_files/seen.json`.
- Log candidates to the Notion "Car Hunt — Tesla & BMW candidates" database
  (data source `collection://9c1a4d55-4553-40df-82e9-4c9833316c63`).

## Daily digest to the user (English)
Report to the originating chat ONLY when there is something new: new qualifying
candidates with price/miles/location/URL and HW4 status. On quiet days stay silent.
Observations go to `~/memory/YYYY-MM-DD.md`, never to MEMORY.md edits.

## Catch-up + live-browser lane (added 2026-12-15)
- Scheduled runs can be skipped when the account is out of tokens (Dec 13-15, 2026: all three car hunts skipped silently). A skipped run is NOT an empty sweep: on the next run, check the gap since the last actual sweep in seen.json/run summaries and search the full gap; report the gap in the digest.
- Tesla.com used inventory, Craigslist by-owner, and AutoTempest need a live browser lane. Search-index snippets alone do not close coverage on those sources; if the live lane is unavailable, log it as a coverage gap, never as zero results.
- Manual catch-up runs follow the same outreach rules: verification asks auto-send; negotiation follows the full-delegation rule above.
