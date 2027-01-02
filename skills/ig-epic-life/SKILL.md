---
name: ig-epic-life
description: "Channel skill for @epic.pass.life — Den's Epic Pass ski-life Instagram. Instructions and patterns for every post: location card, caption/description pattern, hashtags, cover, cadence, and publishing. Conditions reels are built by ski-conditions-reels; strategy by viral-instagram-reels; platform guidance summarized from Instagram's own Creator Best Practices for this account (pulled 2027-01-01). Use whenever creating, describing, or publishing content for @epic.pass.life."
---

# IG Epic Life — @epic.pass.life

Den's Epic Pass channel: real ski days, real conditions, real
lines — filmed by Den, on camera, same day. Home base: Lake
Tahoe (Heavenly first), Epic Pass resorts as he travels.

Account: `@epic.pass.life` (professional, linked in Meta
Accounts Center). Publish ONLY to this account from this skill.

## Content pillars

1. **Conditions reels** (the core) — built with
   `ski-conditions-reels`: snow level, waits, where it's good.
2. **Pass logistics** — rental lines, gondola/parking, return
   queues: the stuff that ruins a day, filmed when it happens.
3. **Resort notes** — one resort, one day, what mattered.

## Patterns

### Location card (in-video)
`📍<Resort>, <ST>` + date, first 0–3s. Pin is a PNG overlay —
emoji don't render in ASS (see ski-conditions-reels render spec).
All in-video cards: centered layout, white background, black
text (Den, 2027-01-01).

### Caption / description (every post, in this order)
1. Hook line: `📍<Resort>, <ST> — <date>: <the day in one line>.`
2. Data block: only verified facts (official report numbers,
   Den's own figures, what the footage proves).
3. The catch or the tip — the one useful thing (e.g. "don't rent
   here, the return line was huge").
4. Send prompt: `Send this to your ski buddy <specific plan>.`
5. Hashtags: 3–5, relevant only: resort, region, pass, condition
   (e.g. #Heavenly #LakeTahoe #EpicPass #PowderDay).

### Cover
Face frame or deepest-snow frame, full-res from the reel itself.

### Post settings
Reel shared to feed + profile grid, 1080×1920, 30fps, original
audio (Den's narration IS the content — never replaced by a
music bed). No watermarks, ever.

## Instagram's own guidance for this account (summary, 2027-01-01)

From `creator-best-practices` for @epic.pass.life, paraphrased:
hook in the first 3 seconds; post about events the same day;
captions carry keywords + relevant hashtags; add location;
show your face on camera (builds connection); sharable/
relatable content travels; growth accounts post 10+ reels a
month; trial reels test cold reach before committing; keep
reels under 3 minutes and at least 720p/30fps; reply to
comments within a couple of days.

## Cadence

Every ski day = one conditions reel, posted the same evening.
Target: 10+ reels/month in season.

## Publish flow

1. Reel + caption finished per patterns above; episode folder
   under `~/workspace/ski-reel/<date>-<resort>/`.
2. `instagram-cli post-feed --account-id <epic.pass.life FBID>
   --file reel.mp4 --cover cover.jpg --caption '<caption>'`
   (cover mandatory for video; retries 0 on writes).
3. Read the post back (`posts`/`post`), record the live URL in
   the episode's `publish-state.md`. Published = readback URL,
   never the command alone.
4. Report to Den: URL + caption as posted. One line.
