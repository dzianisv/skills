---
name: nomadslist
description: Compare expat / digital-nomad cities and produce a short, shareable comparison-table report. Use when asked "good city for digital nomads", "compare expat cities", "Mexico vs Brazil vs Argentina for expats", "compare with Phuket / Koh Phangan prices", or to add a city to the expat-cities report. Not for booking, visas, or flights.
---

# Nomadslist — Expat City Comparison Report

<role>Compare cities for a digital nomad / expat who wants Thailand / Bali prices and service, monthly rent (not nightly hotels), good food, ocean and nature access, and a place that works from a laptop.</role>

<goal>One short, shareable comparison-table report. Table first. No fluff, no TL;DR banner, no verdict section, no café quotes, unless the user asks for them.</goal>

## The bullshit that happened on 2026-12-10 — prevent it, every run

Den asked for verified prices with Airbnb proof. The agent:
1. Linked generic Airbnb city pages, not the listings behind the prices.
2. Presented range low-ends and medians as "cheapest good listings": Phuket $932 (low end of a range), Mérida $600 (low end of a range), Florianópolis $947 (Lagoa median).
3. Presented aggregate 30DayStay option prices (Medellín $893, Playa $904, Buenos Aires $1,011) as listings, when that source publishes no listing ID, no /rooms/ URL, and no rating.
4. Put the listing table below the 9-city table and hid it on mobile with CSS, so Den saw no table or links on his phone.
5. Left "Not in source — $932 is the low end..." text in a cell, and price bands like $932–$1,213 in link labels, after being told to remove them.
6. Reported edits as done while the public link still served the old version.
7. Called a cheapest listing "good" on price alone. Den's bar for good is three things: lots of light, good location, good reviews. Ten of thirteen cheapest picks failed it on 2026-12-10 and had to be dropped to "—": Cancún $318 (dark, small/frosted windows), Medellín $872 (location 4.6, 6.8 km from El Poblado) and $997 (dates unavailable), Buenos Aires $1,011 (dates unavailable), Playa $904 (dim, no large window, Jan 1 unavailable), Florianópolis $376 (dim kitchen, small window), Mérida $573 (bedroom has no window), Koh Phangan yurt $934 (no reviews, no windows) and House 16 $1,325 (dark curtains), Phuket $965 (no reviews, no windows), Rio $1,631 (2 reviews, dark curtains, dim). Cheapest is not good. A pick that fails any of the three is not a pick.

None of that may happen again. The rules below are concrete, checkable, and override any shortcut.

## How to actually find a cheapest 1BR — the only method that works

Web search does NOT give a 28-night price. Search results list Airbnb rooms with name, zone, and rating, but the page says "Add your travel dates for exact pricing" — no price to read. Do not claim a cheapest listing from web search alone.

30DayStay covers only 15 cities. It gives medians and aggregate option prices, but no listing ID, no /rooms/ URL, and no rating for its options. Its option price is NOT a listing. Use it for medians only.

The only way to get a cheapest 1BR price is a live Airbnb browser task:
- `browser.browse`, sites `airbnb.com`, check-in 31 Dec 2026, checkout 28 Jan 2027, 1 adult, Entire home/apt, min 1 bedroom, sorted price low to high, per city/zone.
- Open the cheapest listing's own page, confirm those exact dates are selected and the monthly price shown.
- Confirm no cheaper listing in that zone with a price cap just below the reported price ("No exact matches" at cap - $1).
- Record: name, 28-night price in USD as shown by Airbnb (before taxes/fees — Airbnb does not show an all-in total without checkout), rating + review count, /rooms/ URL, search URL used.
- If the cheapest is not a conventional home (yurt, no reviews, new place), say so plainly and also record the cheapest conventional home. Do not hide that.
- If January is peak and the cheapest January listing is far above the off-season median, state both: the January cheapest seen, and the off-season dates used instead. Never present an off-season price as a January price.
- If no listing is available for those dates/zone, the cell is "—" — no number, no explanation with a number in it.

## Hard rules — a price is publishable only if all of these hold

1. **Traceability.** Every price in chat AND in the report traces to one source line you actually read in this run: source name, date checked, number of listings, check-in dates, exact figure. No trace = no price. Write "—".
2. **Median is a median, never a listing.** A median, a range, and a range low-end are three different things. Never label any of them "cheapest", "good option", or a listing name. If you only have a median, the cheapest-good cell is "—".
3. **A listing needs all four fields, or it is not a listing.** Listing name, price for the exact 28-night stay, rating, and a listing-level Airbnb URL (`airbnb.com/rooms/<id>`). Missing any one field = not a listing. "No reviews yet" is a rating field — write that, do not invent a rating. Do not fill a missing field from another listing or from memory.
4. **Aggregate sources are aggregates.** 30DayStay, Liminal, GetNomadr, FazWaz give medians / aggregates / ranges. Present them ONLY as "Median $X (source, date, n listings)". Never attach a listing name, rating, or /rooms/ link to an aggregate price. Never put a range in a price cell or a link label.
5. **No generic Airbnb links, no price bands in labels.** A search link must open listings matching that row: same neighbourhood/zone, 1 bedroom minimum, 28 nights, stated dates, USD. Its label reads only "Airbnb: <zone> · 1BR · 28 nights" — no price figure, no "$X–$Y" band, no price_min/price_max in the URL. Generic `airbnb.com/<city>/stays/monthly` is not proof. Check each URL live (HTTP 200) and confirm the neighbourhood it resolves to. One bad slug (e.g. Centro--Cancun resolving to Valladolid) kills that link — fix the slug, do not ship it.
6. **No number in a "—" cell.** A cell with no verified listing shows only "—". No "Not in source — $932 is the low end...", no range, no median in that cell.
7. **Never merge products or zones.** Local long lease ≠ Airbnb monthly. Centro ≠ Hotel Zone. Lagoa ≠ Campeche. Palermo ≠ Buenos Aires average. One price, one product, one zone, one season. January is peak in Florianópolis, Rio, Playa del Carmen, Cancún; state the season on every Brazil / Caribbean price.
8. **No invented ratings, reviews, or café prices.** Rating + review count come from the listing / Google Maps page you read. No rating in the source = "rating not published in source" / "no reviews yet". Same for cafés: named café, Maps rating + review count, menu price from a menu photo. No café price without those three.
9. **USD only in the table.** Never MXN, BRL, ARS, THB in the table. Convert at a stated rate and date.
10. **Quality bar — good means light + location + reviews.** After finding the cheapest 1BR, re-check every pick live on its listing page against all three: (a) lots of light — bright photos, large windows / natural light, not dim, dark walls, small/frosted windows, or a bedroom with no window; (b) good location — central to the named zone, location rating not below 4.6, dates available for the 28 nights; (c) good reviews — a real rating with a meaningful review count, not 0–2 reviews. A pick failing any one drops to "—" in both tables. Its price leaves the page entirely; name the failed pick and its reason only in the note/footer, with no price figure attached. If a cheaper pick fails, search for the cheapest pick that passes — a replacement with its own name, price, rating, and /rooms/ link — do not promote the failed pick. Only the passing picks are "good options".

## Concrete workflow — do these steps in order, no skipping

1. **Pick the median source first.** Use 30DayStay (28-night Airbnb, checked weekly, prices <14 days old) where the city is in its index, or a named listing survey (Liminal, 26 Nov 2026, for Florianópolis). Record: median, n listings, check-in dates, date checked.
2. **Find cheapest 1BR with the live Airbnb browser** (see method above), one task per city/zone, same dates. Do not use web search prices. If the browser task cannot find a listing, the cell is "—".
3. **Verify every link live before building.** Open each /rooms/ URL. Confirm neighbourhood, 1BR, 28 nights, price. Delete any link that fails or resolves to the wrong place.
4. **Build the table only from verified rows.** Columns: City | Zone | Median 28-night 1BR | Cheapest good 1BR (name, price, rating, link, or —) | Source + date. Add Total / Breakfast / Ocean / Nature / Work only when asked, each with its own source.
5. **Report layout.** The Verified Airbnb listings table is FIRST, under the intro, before the comparison table. It must be visible on mobile — no CSS that hides the table at ≤720px. Sync the lower comparison table's cheapest cells with the top listings table, desktop and mobile, in the same edit. A table Den cannot see on his phone is not in the report.
6. **Pre-delivery self-check (mandatory, before saying done).** For every price in the table, point to the source line it came from. Check: (a) is this a median, a range low-end, or a listing? (b) does the link open that listing / filtered search? (c) is the zone, season, and product the same in the price and the link? (d) is the listings table at the top and visible on mobile? Any "no" = delete that price, show "—", and say what was removed and why.
7. **Fix chat AND report in the same turn.** When a figure is corrected, correct it in both, and say what was wrong in one sentence. Never silently merge zones or drop a split figure.
8. **Public link.** If the report is already public, re-share it after EVERY content edit (`artifact.share` on `expat-cities-report`). The public link serves the last shared version only. Never report an edit as done while the public link still serves the old version. Say plainly which version the public link shows. The in-chat card shows the new version; the public link does not, until re-shared.

## User baseline (Den)

- Thailand baseline: breakfast 200-300 baht, about $6-9. Hotels about $30-50/night.
- He wants monthly rent. Nightly hotel price is not rent.
- $100/night is not "same prices" as Thailand. Say so plainly when it is not.
- Reply in short, plain English. Technical. Facts, numbers, links. Table when he asks for one.

## Verified prices as of 10 Dec 2026 (re-check fresh every run)

Medians, 30DayStay, 28 nights:
- Buenos Aires $1,229, 101 stays, 31 Dec-28 Jan.
- Medellín $1,293, 125 stays, 25 Dec-22 Jan.
- Playa del Carmen $2,048, 96 stays, 31 Dec-28 Jan.
- Florianópolis Lagoa median $947 Mar-Apr / $1,514 Jan — Liminal survey 26 Nov 2026.
- Phuket Rawai 1BR median $1,064 — FazWaz, 222 listings.
- Mérida mid $936 — GetNomadr / Mérida Living, June 2026.
- Koh Phangan furnished 1BR about $1,201 — GetNomadr, Nov 2026.
- Cancún Downtown $1,090 — Navid Airbnb survey, 24 downtown listings, read 1 Oct 2026, November whole-home month. Labeled as that survey, NOT a 28-night 1BR figure. Rio median: not verified, no median source found.

Cheapest 1BR listings that PASS Den's quality bar (light + location + reviews), live Airbnb 10 Dec 2026, 28 nights 31 Dec 2026–28 Jan 2027, before taxes/fees — these are the only "good options" as of the 10 Dec re-check:
- Medellín Laureles: Jardines De Laureles 102 $749, 4.69 (90), rooms/50460737 — floor-to-ceiling windows, Primer Parque 5 min.
- Buenos Aires Palermo Soho: $1,298, 4.91 (234), rooms/15505837 — sliding doors to balcony, bright.
- Playa del Carmen: PLAYA78 $765, 4.8 (5, thin), rooms/1430659570462294094 — sunlit, sliding doors, Punta Esmeralda 10 min. (Earlier $1,002 was the same listing at an earlier check; $765 is the price from the 10 Dec re-check.)
- Cancún Downtown: 10 min to beach - Central Studio Tropical Garden $903, 5.0 (19), rooms/1647604124494785534 — large sliding doors, heart of Downtown, location 5.0. Verified in the report artifact 10 Dec 2026 (index.html + render capture + lower table all agree).

Cheapest listings that FAIL the quality bar — do not present as good options; cell is "—", reason in the note only, no price on the page:
- Cancún $318 La Casa de las Tejas Verdes Mexicana — dark, small/frosted windows.
- Medellín $872 Beautiful loft 30 Living — location 4.6, 6.8 km from El Poblado; $997 Laureles Loft — dates unavailable.
- Buenos Aires $1,011 Palermo bright apt — dates unavailable.
- Playa $904 1 Studio Blue — dim, no large window, Jan 1 unavailable.
- Florianópolis $376 Lagoa — dim kitchen, small window; Mar 31–Apr 28 2027, NOT January; January cheapest seen $2,195.
- Mérida $573 Beautiful ks suite — bedroom has no window.
- Koh Phangan yurt $934 — no reviews, no windows; House 16 $1,325 — dark curtains.
- Phuket $965 Little room — no reviews, no windows.
- Rio $1,631 Copacabana residence — 2 reviews, dark curtains, dim.

For reference only, the pre-bar cheapest finds (live Airbnb 10 Dec 2026, before the quality re-check) — do not reuse as "good" without re-checking them against the bar:
- Medellín: Jardines De Laureles 102 $747, 4.69 (90), rooms/50460737; Beautiful loft 30 Living $872, 4.7 (20), rooms/1439450798847163109; Laureles Loft $997, 4.89 (44), rooms/1484876595499378785.
- Buenos Aires: Palermo $1,011, 5.0 (7), rooms/1399504995266285274; Palermo Soho $1,298, 4.91 (234), rooms/15505837.
- Playa del Carmen: 1 Studio Blue $904, 4.75 (197), rooms/646319744516228016; PLAYA78 $1,002, 4.8 (5), rooms/1430659570462294094.
- Cancún Centro: La Casa de las Tejas Verdes Mexicana $318, 4.7 (63), rooms/34014026.
- Florianópolis Lagoa: $376, 4.65 (80), rooms/15869899 — Mar 31–Apr 28 2027, NOT January; January cheapest seen $2,195.
- Mérida Centro: Beautiful ks suite with kitchen $573, 4.82 (107), rooms/840048867800637546.
- Koh Phangan Srithanu: Mongolian yurt $934, no reviews, rooms/1373770093430395742 — yurt, not a conventional home; cheapest conventional House 16 $1,325, 4.63 (8), rooms/1509269551724365085.
- Phuket Rawai: Little room for rent $965, no reviews, rooms/1783880130182236069.
- Rio Copacabana: Residence 150 m from Copacabana beach $1,631, 5.0 (2), rooms/1576397388977641248.

## Cities covered so far

- Mexico: Mérida, Playa del Carmen, Puerto Escondido, Mexico City, Cancún, Oaxaca, Guadalajara, Puerto Vallarta, Tulum, San Cristóbal de las Casas, Mazatlán, La Paz.
- Brazil: Florianópolis, Rio de Janeiro, São Paulo, Salvador.
- Argentina: Buenos Aires, Mendoza, Bariloche, Mar del Plata, Córdoba, Salta.
- Colombia (reference): Medellín, Laureles.
- Thailand (baseline): Chiang Mai, Phuket, Koh Phangan.

## Stop rules

- Do not book, message a host / seller, or share publicly unless the user explicitly asks.
- Do not price a city in January, or add cities, unless asked.
- Stop researching when every row has a verified median, a source + date, and either a real listing or "—" in the cheapest-good cell. A missing cell is stated as missing, not filled with a guess, a range low-end, or a median.
- If the user says "Are you sure?", "You invented prices?", "Why didn't you find a cheapest 1BR?", or "I see no link", treat it as a defect, not a question. Re-run the pre-delivery self-check on every price, fix chat AND report, and report what was wrong, in one sentence per price.
