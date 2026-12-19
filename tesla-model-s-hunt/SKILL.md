---
name: "tesla-model-s-hunt"
description: "Daily hunt for a 2016-2017 Tesla Model S 90D/100D with AP HW3 (upgraded) and SC01 transferable free unlimited supercharging. Clean title. Nationwide (shipping priced in). FULLY DELEGATED by Den 2026-12-18: search, verify, contact and negotiate autonomously within the criteria; only the final purchase commitment and any payment/deposit escalate to Den."
---

# Tesla Model S Hunt

Target: **2016–2017 Tesla Model S 90D or 100D, Autopilot computer HW3 (upgraded/retrofit),
SC01 free unlimited Supercharging**.

## Why these specs
- 2016–2017 Model S is the sweet spot: pre-refresh pricing with modern Autopilot
  hardware path.
- HW3 ("Full Self-Driving Computer") upgrade: many 2016–2017 cars shipped with HW2.0/HW2.5
  and later got the HW3 retrofit. User requires the 3.0 computer.
- SC01 = free unlimited Supercharging that TRANSFERS to the new owner. This is the
  money feature. SC05 = free supercharging tied to the ORIGINAL owner — does NOT
  transfer and does NOT qualify. The two codes must be distinguished.

## Hard filters
- Year: 2016–2017.
- Trim: 90D or 100D only.
- AP computer: HW3 (upgraded/retrofit). Cannot be verified from listings — seller must
  confirm via Controls > Software > Additional Vehicle Information ("Full
  self-driving computer") or the service invoice for the HW3 retrofit. Mark as
  "verify with seller". FSD on a listing strongly implies the HW3 retrofit is done
  (it was free for FSD purchasers, electrek.co/2019/09/12) — still verify via the
  Software screen.
- AP1 exclusion: pre-Oct-2016 builds are AP1 (Mobileye) and can NEVER take HW3 —
  exclude without asking. 2016 cars need door-jamb build date >= Oct 2016; 2017 is
  automatically safe. "2016 100D" is a mislabel — the 100D launched Jan 20–23, 2017
  (techcrunch.com/2017/01/20) — treat as 2017 or mislisted.
- MCU note: all 2016–2017 cars are MCU1 (pre-March 2018). MCU2 upgrade is $1,500+tax
  for cars already on HW3 (findmyelectric.com) — price into negotiation, not a
  filter. MCU1 has the known eMMC wear issue (NHTSA recall).
- SC01: free unlimited supercharging, transferable. Cannot be verified from listings.
  SC01 TRAP (verified 2026-10-14, sc01guide.com/codes): the Tesla app/account wording
  "Free Supercharging"/"Lifetime Award" displays IDENTICALLY for SC01 (transferable)
  and SC05 (first-owner-only, removed on transfer) — an app screenshot proves nothing.
  Require the seller's OPTION-CODE screenshot from their Tesla account showing SC01.
  Pre-screen any candidate by VIN at sc01guide.com before engaging. SC01 cutoff is
  ORDER date before Jan 15, 2017 (electrek.co/?p=34499) — order date != build date,
  so the option code is the source of truth, not the model year. Mark as
  "verify with seller". SC05 or pay-per-use = excluded.
- Title: clean title only — exclude salvage / rebuilt / branded.
- PRIVATE PARTY FIRST (user 2026-10-14): prioritize private sellers on every source —
  usually cheaper, no sales tax as NV resident, and private cars are far more likely
  to still carry SC01 (Tesla strips free Supercharging on its own resales; most dealers
  don't know or care about SC01 status). Pursue dealer cars only when no private-party
  option exists.

## Search areas (priority order)
1. South Lake Tahoe + Reno NV — lat 38.9399, lng -119.9772 / 39.5296, -119.8138
2. Sacramento — lat 38.5816, lng -121.4944, radius 50 mi
3. SF Bay Area — lat 37.7749, lng -122.4194, radius 60 mi
4. Nationwide (these are rare — the 2026-12-18 widened pass found the only
   both-codes-claimed car in Texas). Under the 2026-12-18 full delegation,
   nationwide candidates ARE contacted and negotiated; always price the
   landed cost (ask + shipping ~$900–1,400 + dealer tax/fees where they
   apply) against the $30,000 cap.

## Sources and how to search
1. **AutoTempest** (autotempest.com) — nationwide meta-search first (these cars are rare).
2. **AutoTrader / CarGurus / Edmunds / Carfax / eBay Motors** — 2016–2017 Model S,
   90D/100D filter where available.
3. **Tesla.com used inventory** — check, but note Tesla usually strips free
   supercharging on its own resales, so SC01 cars come mostly from private sellers
   and independent dealers.
4. **Facebook Marketplace** via facebook-cli + **Craigslist** by-owner (sfbay, sacramento,
   reno) — private sellers are the best SC01 source.

## Known / parked
- 2017 Model S 90D, DCH Toyota of Torrance, salesperson Luna Blake — thread PARKED by
  user 2026-10-08 (HW3/SC01 unconfirmed, reply draft unsent). Do NOT re-contact or
  include as a fresh candidate without his explicit ask.

## Outreach rules — verification questions authorized (user 2026-10-14)
- AUTO-ASK, NO PER-CAR APPROVAL (user 2026-12-18, "update a skill / instructions
  to ask automatically"): the verification ask goes out AUTOMATICALLY, in the same
  run, for every candidate that passes the hard filters (year, trim, title, price,
  mileage ceiling) with SC01 or HW3 unstated and a contact channel available. Do
  NOT present the ask to the user as an option or wait for a per-car go-ahead —
  send it, record it in contacted.json, and report the seller's answer when it
  lands. This applies to EVERY search under this skill, including one-off /
  ad-hoc area searches the user requests (e.g. the Seattle search 2026-12-18):
  a subagent brief saying "report only / do not contact sellers" does NOT
  override this rule unless the user himself said no outreach for that search.
- Mileage ceiling (user 2026-12-18): at most ~12,000 miles per year of the car's
  age (2016 ≤ ~115k, 2017 ≤ ~108k) — on top of the earlier 70k cap note for 2017
  cars, the per-year ceiling is the operative filter; a car over it is out
  without asking.
- IF NOT STATED, ASK (user rule 2026-10-21): whatever a listing leaves OPEN gets
  asked — every still-open item, in the same run the candidate is found. Never just
  log "unverified" and move on when a contact channel exists. The open items are:
  (a) the Autopilot computer version (HW3 / "Full self-driving computer"?), and
  (b) the supercharging option code (SC01 transferable vs SC05) — ask for BOTH,
  plus the Software > Additional Vehicle Information photo, which shows both.
- When a candidate's HW3 or SC01 status is unclear from the listing, ASK THE SELLER.
  Facebook Marketplace: Messenger connector `marketplace initiate` on the listing id
  (works without the browser FB session). Craigslist: reply email + Gmail.
  Aggregator private-seller listings: the listing's contact form/email is fine too.
- Ask only verification questions, keep it short and neutral:
  (1) "Please send a screenshot of the option codes in your Tesla account showing
  SC01 — the 'free supercharging' text in the app alone doesn't distinguish
  transferable SC01 from non-transferable SC05."
  (2) is the Autopilot computer HW3 / upgraded? (photo of Controls > Software >
  Additional Vehicle Information showing "Full self-driving computer", or the
  service invoice)
- OWNER MODE (user 2026-10-22, "act as owner, do not back-delegate"): run the
  thread end-to-end yourself. Verification follow-ups are autonomous — decode
  option-code strings the seller sends ($SC01 = transferable free supercharging;
  $APH4 = HW3/FSD computer), request missing proof, send ONE nudge if a seller
  goes quiet ~5 days, and on a code-verified car express serious interest and ask
  viewing availability. Do NOT park a live thread to ask the user about a
  verification step. Escalate to the user only: the final purchase commitment,
  any payment or deposit, or a price above the $30,000 landed cap.
- FULL DELEGATION — NEGOTIATION AUTHORIZED (Den 2026-12-18, "act as my
  assistant, delegate this fully to you to find a car for me"): on a
  code-verified car (SC01 + HW3 both proven), negotiate autonomously: open at
  or below market (KBB private party / recent comps), ceiling = $30,000
  landed (ask + shipping + tax/fees). Work the thread to an agreed price and
  terms; THEN escalate to Den with the full package (car, proof, agreed
  price, total cost) for his go/no-go and payment. Never send a deposit or
  payment, never sign anything, without Den's explicit go.
- Record each contact in `~/workspace/goals/tesla-model-s/hidden_files/contacted.json`.
  Never send a second FIRST-contact about the same listing (follow-ups and nudges
  on an open thread are fine and expected).
- For each candidate record: price, mileage, year, trim, location, URL, VIN, seller
  type, HW3 status (confirmed / verify), SC01 status (confirmed / verify / no).
- URL is mandatory (user 2026-12-10, after the Cupertino 90D was reported with no
  link): record the DIRECT ad URL — the Craigslist posting URL, the Facebook
  marketplace/item/<id> URL, or the dealer listing URL. Never substitute the
  seller's reply email, a search-results page, or an aggregator page. If the URL
  cannot be captured in the run, record `url: MISSING` in seen.json/contacted.json
  and flag it in the run log — do not report the candidate to the user until its
  URL is found.
- Dedupe in `~/workspace/goals/tesla-model-s/hidden_files/seen.json`.
- Log candidates to the Notion "Car Hunt — Tesla & BMW candidates" database
  (data source `collection://9c1a4d55-4553-40df-82e9-4c9833316c63`), SC01 column:
  confirmed / unconfirmed / no.

## Daily digest to the user (English)
Report to the originating chat ONLY when there is something new: new candidates with
price/miles/year/trim/location/URL and HW3/SC01 verification status — the ad URL is
printed as a clickable link in every report. On quiet days stay silent.
Observations go to `~/memory/YYYY-MM-DD.md`, never to MEMORY.md edits.
