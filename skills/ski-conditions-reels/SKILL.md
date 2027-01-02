---
name: ski-conditions-reels
description: "Daily ski-resort conditions Reels from Den's own footage plus verified resort data: snow level (new snow / base), lift wait, and where the good snow is. Use when Den sends slope/lift clips or asks for a ski conditions reel for a resort and date. Strategy comes from viral-instagram-reels (3-second hook, sends CTA, caption SEO, Trial Reels); render spec comes from make-story (vertical ASS cards on own footage). This skill owns the ski-specific parts only: the data-verification rule, the beat arc, and the episode folder."
---

# Ski Conditions Reels

One reel per resort per day: what the snow actually is, how bad the
waits are, and where to ride — proven by Den's own footage, numbers
only from the resort's official report.

## Den's feedback — all binding (2027-01-01, from the Heavenly episode)

1. **Listen to the footage sound first.** Transcribe every clip;
   Den's narration defines what the footage shows and what the
   story is. (See Transcribe first.)
2. **Name the resort.** Never a generic "Tahoe" card when the
   resort is known.
3. **Location card pattern: `📍<Resort>, <ST>`** — e.g.
   `📍Heavenly, CA`. Pin emoji + resort + state, date on the
   second line.
4. **Den's own figures are the data.** His stated wait time goes
   on the footage it describes — and ONLY on that footage. His
   chat shorthand does not re-label footage his narration
   identifies differently (his "lift line 20m" note did not make
   the rental-return queue a lift line).
5. **Selfie segment is mandatory** when the day's clips have one.
6. **Caption = footage, per second.** Every card verified against
   the exact frames under it. (See Caption–footage match.)

## Inputs

- Den's own clips from that day (slope POV, lift line, lodge, selfie).
- Resort + date. If the resort is not named and cannot be read from
  the footage/signage, ask once — never guess it into a card.

## Transcribe first (hard)

- Den narrates in his clips. Transcribe every clip's audio
  BEFORE writing any card (faster-whisper, local; Russian or
  English). The narration is the primary source for what the
  footage shows and what the story is — visuals alone mislead.
- 2027-01-01 failure: the lodge crowd was captioned "lift line"
  from visuals; Den's own narration in that clip says it is the
  rental RETURN queue ("очередь на сдачу") and advises not
  renting there. Three versions shipped before anyone listened.
- Save the transcript in the episode's `sources.md`. A clip with
  no speech is noted as no-speech, not assumed silent-topic.

## Data rule (hard)

- Snow numbers (24h new snow, base depth, lifts/trails open) come
  ONLY from the resort's official snow report / lift-status page,
  checked the same day. Log source URL + check time in `sources.md`.
- Wait time: only the resort's official app/page figure, or Den's
  own timed observation labeled as observed ("~20 min at 10am").
  A crowded clip proves "PACKED", never minutes.
- Anything unverified becomes a visual claim the footage itself
  proves ("boot-deep", "empty trees", "fresh lines at 3 PM" from
  the clip timestamp) — or it is cut. No invented numbers, ever.

## Beat arc (20–30s, proven 2027-01-01 draft)

1. 0–3s HOOK: location card `📍<Resort>, <ST>` big, date on the
   second line, over the most striking frame (line crowd or
   deepest powder).
2. Wait: lift-line clip + card `Line: <figure or PACKED>`.
3. Snow level: powder/board-buried clip + card
   `New: <X"> · Base: <Y">` (verified) or visual-only claim.
4. Conditions: best riding clip + card naming the zone
   (`Trees: EMPTY`, `Fresh lines after 3 PM`).
4b. Selfie: if the day's clips include Den filming himself, that
   segment MUST be in the reel (face = proof it's his day) —
   trimmed to the clean, un-rolled window only (2027-01-01:
   Heavenly selfie was clean 14.5–17.5s of the clip, rolled
   after; Den flagged its absence in v1 as a defect).
5. Verdict (optional, 2–3s): `Worth it today: YES/NO` — only when
   the data supports a verdict.
6. End card: `Send this to your ski buddy` (sends drive reach —
   see viral-instagram-reels).

## Caption–footage match (hard)

- Every card is verified against the EXACT frames under it, per
  second — not against the segment as a whole. A card may only
  run while the footage under it shows what the card says.
- `Lift line: 20 MIN` runs only over wide shots of the actual
  line; the same clip's close-ups (one person's back, a board)
  do not carry it. `Powder: BOOT-DEEP` runs over Den in the snow
  (selfie/sitting footage), not over a riding POV.
- Before delivering, extract a frame from the middle of every
  card's window and check the match. A mismatch fails QA.
  (2027-01-01 v2 failed this twice: line card drifted onto a
  close-up, deep-snow card sat on board POV instead of the
  selfie — Den caught both.)

## Render (inherits make-story)

- 1080×1920, 30fps, H.264 yuv420p, crf 22, veryfast, `-threads 2`.
- Emoji do NOT render in ASS here (libass shows tofu, even with
  Noto Color Emoji as the style font). The 📍 in the location
  card is a PNG overlay: render the glyph with PIL
  (`ImageFont.truetype(NotoColorEmoji.ttf, 109)`,
  `embedded_color=True`), crop/resize, `overlay=` in ffmpeg
  for the hook window only.
- ASS cards (Den, 2027-01-01, supersedes the black-box style):
  CENTERED layout — middle-centre alignment, text centred;
  WHITE background box, BLACK text. Noto Sans Bold,
  `PrimaryColour=&H000000`, `BorderStyle=3`,
  `BackColour=&HFFFFFF`, Outline 14 (the outline is the box
  padding — 0 renders no box). Applies to every card including
  the 📍 location card (pin PNG + black text on white box).
- Original audio kept at 0.7, 2s fade-out at the end.
- Per-segment roll check: phone clips roll as the rider turns —
  view frames at start/middle/end of every segment and trim
  rolled tails BEFORE the build (2027-01-01: clip 3 went fully
  sideways after 8s; segment cut to 2–8s).
- Verify before delivering: `ffprobe` (1080×1920, duration) +
  visually check ≥3 frames (hook card, one data card, end card).

## Episode folder

`~/workspace/ski-reel/YYYY-MM-DD-<resort>/`:
`sources.md` (clip inventory + data sources), `script.md` (beats +
claim source per card), `cards.ass`, `reel.mp4`, `publish-state.md`.

## Caption

First line = keyword hook (`Heavenly today: 8" new, gondola line
packed — trees were empty.`). Then the data block (new/base/lifts/
wait, as verified), then the send prompt. 3–5 hashtags max.
Strategy details: `viral-instagram-reels`.

## Publish

Only on Den's explicit go. Publish via the Instagram connector,
read the post back, record the live URL in `publish-state.md`.
Trial Reels first when the goal is cold reach and the account is
eligible.
