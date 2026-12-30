---
name: app-builder
description: how to build, test and ship an Android app end to end as an AI agent — Google AI Studio first, then GitHub CI, emulator smoke tests, and a real-phone proof gate.
---

Learned building Convert264 (dzianisv/h264-converter, v0.1.0–v0.1.8, Nov 2026). Reference implementation for the CI and test setup below lives there.

## PRD FIRST — define the product requirements before anything else

- If the user has not specified the product requirements, STOP: define the PRD first — before wireframes (§0), before AI Studio, before any code. Derive the requirements from the user's ask, the app idea, and comparable apps, and write them as a checkable list: each requirement one line, stated so it can later be verified working or not working.
- If the user HAS specified requirements, record them into the PRD home (below) verbatim before building — never silently narrow, drop, or reinterpret them.
- PRD home — use the first available, checked in this order: (1) Notion, when it is connected/available — the product spec page; (2) another notes app the user has connected/available; (3) `docs/prd.md` in the project repo. One canonical PRD in one home; every update edits that same document in place, never a second copy elsewhere.
- The PRD is the contract for the whole build: wireframes (§0) map to it line by line, and the app is complete only when every PRD requirement is implemented AND validated working on the real path AND the app is published on Google Play. A build that stops short of the PRD is unfinished work, not a shipped app. (DocsApp, 2026-12-29: features were built and 'shipped' with core PRD requirements — recognize, classify, index — never implemented; the agent had no PRD in front of it to be audited against.)

## 0. Wireframes FIRST — before any code

- Draw the end-state wireframes before writing code or opening AI Studio: every screen, plus the key states (empty, permission denied, processing, failed, duplicate). A flow map shows how screens connect.
- Check the wireframes against the product requirements line by line: every PRD bullet maps to a visible element on a screen. A requirement with no screen is a design gap — fix the wireframe, not the user's expectations. (DocsApp, 2026-12-23: the PRD said "automatically list all docs on the phone" + "docs grid", no wireframes existed, and v0.1.4 shipped import-first with a silently empty grid. Den caught it on his phone; a wireframe pass would have caught it before code.)
- The owner approves the rendered wireframes before the build starts. The build then follows them: a shipped screen that differs from the approved wireframe is a defect, or goes back for re-approval.
- **One image per wireframe — never one combined sheet.** Each screen/state is delivered as its own PNG so the owner can open, read, and comment on a single screen at phone size; a 10-frame contact sheet is unreadable on a phone and hides defects (DocsApp, 2026-12-29: Den — "create image per wireframe, don't put everyone one image"). A combined sheet may exist as an extra, never as the deliverable.
- Deliverable: rendered PNG on white + the editable source (HTML/SVG) beside it in the project workspace, and the PNG on the product spec page (Notion) next to the PRD — one canonical reference. Owner corrections update source, PNG and spec page in the same pass.

## 1. Build FIRST in Google AI Studio

Free, prompt-based, generates Kotlin + Jetpack Compose native Android apps, embedded Android Emulator in the browser, no local setup: https://aistudio.google.com/welcome — start at https://ai.dev/apps?features=build_android_app.

- Its emulator often never connects in a cloud/headless browser (stuck on "Connecting to device..." for 40+ min across sessions). After one fresh reload + ~10 min, stop waiting and move to the ZIP export below.
- GitHub export from AI Studio: if the AI Studio GitHub App is already installed for the account, the link flow loops to GitHub app-settings instead of back to AI Studio's callback — no repo is created. Do NOT uninstall/reinstall the app. Use Export → Download as .zip, then `gh repo create` + git push from the CLI.
- AI Studio offers no APK download — its Install button is USB-only. The APK comes from CI after handoff.
- With a Google Play developer account, AI Studio can publish directly to an internal testing track (it auto-creates the app record, packages the bundle, uploads to Play Console).

## 2. Handoff to Android Studio / local dev

- GitHub repo first; rename `com.example` to a real applicationId before the first release.
- **ApplicationId namespace: `cc.agentlabs.<app>` for every new app** (Den, 2026-12-29) — e.g. `cc.agentlabs.convert264`. Do not use a personal-domain namespace for a new app. An app already published on Play keeps its existing package forever (Play package names cannot change) — the rule binds new apps at creation time, before the first upload.
- Keep `versionCode`/`versionName` in sync with the release tag.
- Transcoding: FFmpeg cannot be bundled in AI Studio — use AndroidX Media3 Transformer as the transcoder there. FFmpeg only after handoff to Android Studio/local dev.

## 3. CI — three workflows

All on `ubuntu-latest`, Temurin 17, `gradle/actions/setup-gradle` for caching, `platforms;android-36` + `build-tools;36.0.0` via sdkmanager. CI-generated keystore = debug-signed — say so in the release notes (a future properly-signed build needs a reinstall, not an update).

- **Android PR** (push to main / PR): unit tests + `assembleDebug`, upload the debug APK as an artifact.
- **Android Release** (push tag `v*`): unit tests + `assembleRelease`; aapt2 merged-manifest audit (`dump badging` — package name, versionName == tag, expected permissions); aapt2 share-intent audit (`dump xmltree` — SEND / SEND_MULTIPLE / VIEW present, `video/*`, `content` + `file` schemes); dex-not-obfuscated check (e.g. `Lkotlin/coroutines/Continuation;` present in classes.dex); publish with `softprops/action-gh-release`.
- **Emulator Smoke Test** (push tag `v*` + workflow_dispatch): `reactivecircus/android-emulator-runner` (Linux + KVM, x86_64, google_apis, API 35, Pixel profile, `-gpu swiftshader_indirect -noaudio -no-boot-anim`), runs the instrumented test suite via `connectedDebugAndroidTest`.

## 4. Emulator smoke testing

- Prefer an in-process instrumented Compose test over an adb/uiautomator driver — the driver flakes on boot timeouts, broken pipes, System UI ANRs, and empty dumps.
- Assert real outcomes, not screenshots alone: output file exists, ffprobe duration matches the trim, success screen shown, share intent loads the video.
- Include a generated sample clip / Try Sample Clip so the test needs no real file.
- Gate emulator readiness on `ro.build.version.sdk` before starting Gradle.
- Evidence: screenshots at every step + screenrecord chunks, in run-stamped dirs (`tool/smoke-screenshots/<run-id>-<timestamp>/`), never overwritten, uploaded as CI artifacts (30-day retention). LOOK at the screenshots and check the layout (clipped / overlapping / unreadable) — a green test with no visual check is not done.
- Test hardening that proved necessary: screenshot helper must catch Throwable (PixelCopy can throw), retry Compose idle waits, poll MediaStore up to 60s for the scanner to settle.

## 5. Media3 progress — log the state, not just the percent

`Transformer.getProgress()` — log the raw `ProgressState` (NOT_STARTED / WAITING_FOR_AVAILABILITY / AVAILABLE / UNAVAILABLE), never just the percent. Percent ramps on slow encode paths and jumps 0→99 on fast ones (setup takes the time, encode is quick); WAITING is not UNAVAILABLE. While WAITING, show an indeterminate bar + a note that the encoder doesn't report progress yet; show a determinate percent only when Media3 actually reports one. Never fabricate a time-based percent estimate.

## 6. Share intents — the Convert264 lesson

- `ACTION_SEND` + `ACTION_SEND_MULTIPLE`, `video/*`, category DEFAULT, with an explicit `android:label` on the filter (e.g. "Convert to H.264") so the share-sheet entry is unmistakable.
- `ACTION_VIEW` needs BOTH the MIME type AND the scheme (`content` + `file`) — a mimeType-only VIEW filter can never match an intent carrying a `content://` URI and a video type, so the app never appears in "Open with".
- The handler must accept shares whose type is null or `*/*` (common for file managers, Drive, messengers): collect URIs from EXTRA_STREAM (single or list), clipData, and intent.data, and validate by resolver type or file extension — don't trust the MIME type.
- No blanket `*/*` filter — it would put the app in every share sheet.
- Verify in the shipped APK, not just in source: aapt2 `dump xmltree` for the filters, and prove resolution in the emulator with `PackageManager.queryIntentActivities` for SEND / SEND_MULTIPLE / VIEW.
- A null-type or `*/*` sender still cannot *see* the app in the share sheet — that is a platform limitation; the handler accepts such a share if it ever reaches the app.

## 7. UI rules — standard Material 3 components ONLY

- Plain default `TextButton` / `OutlinedButton` / `FilledButton`, `SegmentedButton`, `ListItem`, `RangeSlider`, `LinearProgressIndicator`, stock theme colors and type scale. No custom hex, shapes, elevations, or button styles. Delete the AI Studio template's custom palette.
- **Reference-product fidelity includes how the reference uses its accent color.** When the design target is a named product, copy its color *roles*, not just its palette: in pro desktop apps the accent marks selection, focus, playhead/active states and readout values, while primary action buttons take the reference's own (usually neutral/dark) button treatment. Promoting the accent into large filled buttons is a form error of the same class as wrong shapes, and the §8 capture comparison must check color roles explicitly. (ReVid, 2026-12-30: the Premiere redesign shipped the blue accent as the big Convert button fill through three versions; the owner rejected it — "Blue button is not a style of Adobe" — and the fix made every button charcoal, keeping blue only for the tab indicator, playhead, slider range and values.)
- No capability claim in the UI without a test proving it — never claim "USB-OTG ready" without a real OTG test on a real device.
- Trim screens must show the video: a real frame at the trim position (re-extracted as the handles move) + a muted preview player. Never just a slider and times. Note: a live player surface photographs as a black box in emulator screenshots (PixelCopy + swiftshader cannot capture it) — prove playback by the advancing position, and photographically verify the paused still frame instead.
- Show real screenshots from smoke runs, never mockups. A claimed artifact is not a delivered one.

## 8. Release discipline

- A version is "built", not "done", until it runs on a real phone — emulator software-encoder behaviour (progress, speed, surface rendering) differs from a hardware encoder.
- If a tagged version fails its own screenshot check, delete the tag/release and ship the fix under the next version; never announce a version that failed verification. (Convert264 went v0.1.4 → v0.1.8 this way: v0.1.5–v0.1.7 were built, failed the check, and were deleted, never announced.)
- Re-inspect the published APK from the release before announcing it: package, versionCode/versionName, dex not obfuscated, intent filters present.
- **The release page shows EVERY tab and screen, not just the main flow.** Embed a labeled screenshot of every tab, every screen, and every key state in the app (settings included, full-length — scroll-capture long screens so every control is visible somewhere). A screen missing from the release page is a release defect: the owner verifies behavior (e.g. that an API-key field changed or disappeared) from these captures, and a flow-only set hides exactly the screens they check. (DocsApp, 2026-12-29: v0.1.17 notes carried only the pipeline flow; Den could not verify the Settings/API-key tab and sent the release back.)
- **The GitHub Release page shows the testing screenshots.** Embed the emulator smoke screenshots (main flow, key action, result screen) directly in the release notes: commit them to `docs/smoke-screenshots/<tag>/` in the repo and embed those URLs in the release body, and also attach the PNGs as release assets. CI artifacts expire in 30 days and nobody downloads them — a text-only release page is not done, the screenshots on the page are the proof a reader can check at a glance. (DocsApp, 2026-12-23: Den asked for this after v0.1.4 shipped with screenshots only in CI artifacts.)
- **Design verification is a visual comparison, never a checklist.** Before any release is reported as implementing an approved design, put the build's actual smoke captures side by side with the approved wireframes and diff the FORM, not the inventory: component shapes (square vs rounded/pill), type size and density, spacing and padding, control forms (slider/button/card styles), corner radii. Correct colors, present elements, preserved testTags and green tests prove the build works — they do NOT prove the design landed. If the captures' form language differs from the wireframes' (e.g. the wireframe shows flat, square, dense desktop-style controls and the build renders rounded, spacious mobile components), the design is NOT landed: iterate under the next version and do not report it as done. The reviewer of the comparison is the agent shipping the release, in the same session, before the report — not the owner after it. (ReVid, 2026-12-29: v0.4.0 shipped with the approved palette and panels but default Material 3 pill buttons, a thick rounded slider and airy cards; it was reported as "design landed" off a token/test checklist, and the owner rejected it twice — "not Adobe style" — before the form pass in v0.4.1.)

## 9. Play autopublish secret — acquiring `PLAY_STORE_SERVICE_ACCOUNT_JSON`

Every app repo's publish workflow needs this GitHub secret. The value is a JSON key for the account-level Play service account `playstore-deploy@opencode-mobile-deploy.iam.gserviceaccount.com` (VIBE TECHNOLOGIES developer account; one key serves every app). GitHub secrets are write-only — a key already set on another repo (e.g. dual_cameras) can never be read back. Acquire a fresh key:

1. **Gate first: 2-Step Verification.** Since 2025-05-13 Google blocks Cloud Console entirely for Google accounts without 2SV ("Google Cloud access blocked … enforce 2-step verification"). Check this before anything else. Enabling 2SV is Den's own security change — never enable it for him; if it is off, that one step is his, then resume. (ReVid, 2026-12-26: dzianisvv@gmail.com had no 2SV; console unreachable until he enables it.)
2. **Create the key** in Cloud Console under an account that owns the project: project `opencode-mobile-deploy` → IAM & Admin → Service Accounts → `playstore-deploy@…` → Keys → Add key → Create new key → JSON. The browser downloads the JSON file. Never paste its contents into chat or logs — file path only.
3. **Store it in Bitwarden Secrets Manager** (project `shared_infra`) via `secretsmctl`, and read back + hash-compare. This is the durable copy every future repo setup pulls from.
4. **Set the GitHub secret** via API: GET `/repos/<repo>/actions/secrets/public-key`, encrypt the JSON with a libsodium sealed box (PyNaCl `SealedBox`), PUT `/repos/<repo>/actions/secrets/PLAY_STORE_SERVICE_ACCOUNT_JSON` with the returned `key_id`. Verify by listing the repo's secrets (names only). A venv with pynacl lives at `~/workspace/.venv-ghsecret`.
5. **Delete the downloaded JSON** from disk once both stores verify.
6. **Prove the pipeline**: dispatch the publish workflow for the current tag; verify internal track = the new versionCode, status completed; production = same versionCode as a draft. An app that has never had a production release can only receive `status=draft` via the API — Den submits that first draft for review once in Play Console; after approval, set `PROD_STATUS: completed` in the workflow and every later tag rolls out to production at 100% automatically.

## 10. Store listing text — ASO (referral order: `growth-aso` first, `aso` second)

**Referral order (Den, 2026-12-29):** for store listing / ASO work, try **`growth-aso`** FIRST — it is the house Play ASO lane. The **`aso`** skill is the second pass: use it after `growth-aso`, not instead of it.

Listing text (title, short description, full description) is optimized with `growth-aso` first, then the **`aso` skill** — installed at `~/workspace/custom-skills/aso/SKILL.md`, source: [arnabbagxd/brand-building-skills](https://github.com/arnabbagxd/brand-building-skills) `skills/aso` (Den's order 2026-12-29). Load them before writing or changing any store listing; do not improvise listing copy from memory.

The rules that bind every listing here:

- **Title (30 chars max, highest keyword weight):** `[Brand] – [Primary Keyword] [Differentiator]` — fill the 30 chars, never keyword-stuff. Example (ReVid, 2026-12-29): `ReVid – Video Converter No Ads` = 30.
- **Short description (80 chars):** second-highest weight — lead with the primary action keyword, add the top secondary keywords (formats, the search phrase users actually type, e.g. "HEVC to MP4"), keep the differentiator.
- **Full description (Play: text is indexed):** the first two lines sit above the fold and carry the primary keyword + the primary benefit; keywords appear naturally through the body; use-case lines and a closing CTA end it. iOS descriptions are not indexed — there, the same text is conversion copy only.
- **Source of truth:** the listing lives in the app repo at `tool/play-store/listing.md`; every change lands there (PR) and is applied to Play the same session via the Publisher API (edit → `listings.update` en-US → commit), then verified by reading the live listing back in a fresh edit. A listing changed only in the repo, or only in the Console, is unfinished.
- Screenshots/icon follow §11 and the `aso` skill's screenshot/A-B-testing sections; run Play Store Listing Experiments for hero changes once the app has traffic.

## 11. Store cards — screenshots, feature graphic, gallery sets

- **Authorities, not copies:** gallery order AND design rules live in `growth-design` (launch gallery order: hero → core action → proof → differentiation → CTA; one-glance rule, headline length, accent word, real captures only, one consistent visual system). Load `growth-design` before building cards — this section only adds the production, gate and ship mechanics. `product-hunt-launch` is for the Product Hunt launch itself, not card design.
- **Listing text is not cards:** title, short and full description follow the §10 referral order (`growth-aso` first, `aso` second) — this section governs only the visual assets.
- **Production route:** the `app-store-screenshots` Next.js editor (named by `growth-design`) is the preferred tool when a live browser session is available. Fallback, proven end to end without a browser session: compose the cards from real app captures with the app repo's own pipeline.
- **Critique gate is mandatory before ship:** render a contact sheet of the full set and inspect it at full size AND at 300 px wide. The gate catches real defects — the same capture repeated across slots, clipped UI text, a headline that doesn't match its visual, a CTA photo clipped by a footer strip. Fix and re-check; a card set that skipped the gate is not done.
- **Ship path (Play):** commit the card bundle to the repo → run the repo's update-screenshots workflow → verify with the verify-listing readback that the live sha order matches the bundle. Only then is the set live. App Store set: same story order at Apple size; until an iOS listing exists it is an assets-only deliverable in the repo.
- **Accepted-limit honesty:** when a slot's ideal capture does not exist, use the best real capture that does and record the limit in the PR/report. Never fabricate UI, mock a screen, or generate a fake capture to fill a slot.

## 12. Pre-ship defect checklist — classes that keep recurring

Walk every screen and state against this list before any release is announced. These are defect *classes*, not one app's bugs; each has shipped at least once.

1. **Verify the artifact, not the build log.** Download the shipped binary and read its signer identity and version from the artifact itself. An unsigned or wrongly signed build is not a release, whatever CI said.
2. **Every control does something visible — in every mode it offers.** A slider/switch/toggle that changes state but not the screen is a defect. Audit each control in each of its modes, not just the default one.
3. **Every number carries its unit, in the selected unit system.** Headline values, rows, strips, graph axes. Audit conversions at the system boundary: a value already delivered in the target system must not be converted a second time, and every derived quantity (ratios, depths, totals) is re-derived per system, not scaled by a factor borrowed from the other system.
4. **The provider's semantics beat a home-grown heuristic.** When a provider classifies its own data (types, categories, splits), ship that classification. An override heuristic needs ground-truth proof against the provider's raw response, field by field — and when the user disputes a displayed value, fetch the raw response and compare before defending the app.
5. **Local time is the only time.** Timestamps are grouped, bucketed and labeled in the subject location's local timezone (the provider's offset), never the server's or UTC's. Weekday and date labels are computed from the actual dates — a hardcoded label list is wrong on six days out of seven.
6. **A chart plots what its label says.** Data series, axis unit and title are the same quantity. A placeholder series behind a real label is a shipped lie, not a simplification.
7. **No dead rows.** A field the provider does not supply gets no permanent placeholder row ("--" forever). Drop the row or use a provider that has the field.
8. **Respect system insets on every screen.** Status and navigation bar zones stay clear of app content; verify from a real device screenshot, top and bottom edges, not from the layout code.
9. **Every remote load has an error state with retry.** A silent blank screen on failure is a defect. So is an empty result that looks like a loading state.
10. **Review every screen, not the hero screen.** Defects cluster on the screens nobody opened during the build. The pre-release pass opens each screen, each toggle state, each unit system, at least once.
11. **Pipeline order: the primary artifact lands first.** Optional downstream steps (store publishing, notifications, mirrors) run after the release exists and are structured so their failure cannot block or erase it.
12. **Name one-time manual gates before building automation.** Steps an API cannot perform (creating the store record, the first review submission, an identity check) are listed as owner gates at project start — never discovered after the automation is built and waiting on them.
13. **Data-safety declarations cover every granularity the store detects.** Any data the app transmits off device — directly, through an SDK, or as a parameter to a third-party API — is "collected" for the declaration, even when the app has no backend of its own; a transfer to a service provider acting on the app's behalf is declared collected-but-not-shared, never omitted. Declare every variant of each category that can actually leave the device, at the finest granularity the form offers: an app that requests fine location and sends coordinates out declares BOTH precise and approximate location, because the OS may deliver approximate and the store's checker rejects the undeclared type. Before submitting, map every permission and every outbound request to its data-safety rows — the map is part of the release check, not a form filled from memory.

## 13. Third-party API keys — never ship a permanent raw key in the app

- A shipped app never carries a permanent third-party API key (LLM or otherwise) embedded raw in the binary: anyone can extract it, and revoking it bricks every installed copy with no recovery path. (DocsApp, 2026-12-29: the plan was to embed Den's Gemini key directly — corrected by Den before it shipped.)
- Default architecture: a thin **LLM proxy** — a Cloudflare Worker or a Firebase Cloud Function — holds the key server-side as a secret; the app calls the proxy endpoint, the proxy calls the provider. Rotating or revoking the key is then a server-side change that reaches every install instantly.
- Acceptable alternative: an embedded key that is **revocable** (its own quota/project, killable without touching other services) — and then the app MUST handle revocation: on an auth/quota failure from the provider it falls back to its offline path and shows an "update required" prompt that takes the user to the store listing, because the fix ships as an app update with a fresh key.
- Either way the app keeps a working offline/no-key path, and a user-supplied own key in Settings (when offered) bypasses the proxy and talks to the provider directly.
- **Verify the model is alive for a NEW account before shipping it.** Providers retire models for new users while old keys keep working (Gemini: `gemini-2.5-flash-lite` 404s "no longer available to new users" on a fresh project). A live call with the actual production key/project is the only proof; make it before the release that depends on the model, and record the working model name in the TDD.
- **A secret that "exists" is not a secret that is set.** A standalone secret-create call can leave an empty binding (Cloudflare API, 2026-12-29: the secret listed with the right name/type while the Worker still read it as unset). Set Worker secrets in the script-upload metadata (`bindings[].text`), or follow any secret write with a live request that proves the value is present (the proxy answering 503 `not_configured` after a "successful" secret PUT was the tell).
- **Firebase is not free-tier deployable on a fresh project.** Cloud Functions (2nd gen) AND Secret Manager both refuse without a linked billing account (Blaze). Check billing before choosing Firebase as a proxy host; default to Cloudflare Workers (no billing gate) unless the project already has billing.
- **When an architecture change supersedes a settings surface, delete that surface in the same release.** The proxy made the in-app "paste your Gemini key" field obsolete; it lingered two releases and the owner's first question was "Why we need API key configuration now?" Obsolete config UI is a defect, not a fallback.
- The key value never transits chat, logs, memory, or the repo: it moves browser → provider console / proxy secret store only. On the owner's explicit order the one exception is a direct transfer into the owner's own secrets manager via `secretsctl`, from which the proxy secret is set by API (DocsApp, 2026-12-29).

**Recipe — Gemini proxy on a free-tier key (proven end to end, DocsApp 2026-12-29):**

1. **Mint the key.** Google AI Studio (aistudio.google.com/apikey) under the organisation account → Create API key in a dedicated project for this app, name it after the app. Free tier is enough for refinement-class calls; the key stays server-side, so its quota is the app's shared quota — rate-limit in the proxy.
2. **Store it in the owner's secrets manager first** (`secretsctl` / Bitwarden SM, project `shared_infra`, name `<APP>_GEMINI_API_KEY`) — on the owner's order, the browser retrieves the value once and it goes straight into the store; from then on every rotation is an API call, never another browser/dashboard session. Never the repo, never chat, never the app binary.
3. **Host: Cloudflare Worker** (free tier, no billing gate — Firebase needs Blaze on a fresh project, §13). One script, two routes: `GET /health` → `{ok:true,...}`; `POST /refine {ocrText, fileName}` gated by an `X-App-Token` header (a shared app token — obfuscated copy in the app, a speed bump, not a credential) → Gemini `generateContent` with the key in the `x-goog-api-key` header → return the provider JSON in the app's own schema. Stateless: cap body (~32 KB) and input (~6k chars), never log bodies, per-IP in-memory rate limit (~30/min).
4. **Set the secrets in the script-upload metadata** (`bindings[].text` for both `GEMINI_API_KEY` and `APP_TOKEN`) — a standalone secret PUT can list as set while the Worker reads it empty (§13). Error contract the app relies on: 401 bad token · 403 `key_dead` (provider rejected the key → app shows "update required") · 503 `not_configured` · 502 upstream.
5. **Verify the model with the production key before shipping** — free-tier/new projects lose retired models first (2026-12-29: `gemini-2.5-flash-lite` 404 "no longer available to new users"; the live model was `gemini-3.5-flash-lite`). Proof = a real `/refine` call returning the app's schema, not a health check.
7. **Document the gateway in the product TDD** before calling it done: host + account IDs and which identity owns each account, routes/limits/error contract, the model name, secret custody by NAME and store location only (never values), the exact deploy call, the post-deploy live verification, and the rotation runbook. An undocumented gateway is tribal knowledge that dies with the session (DocsApp, 2026-12-29).
6. **App side:** default refinement = the proxy URL; on 401/403/503/502 the app names on-device and, for a dead key, shows a non-blocking "AI naming unavailable — update the app" prompt. No key field in Settings (§13: delete superseded surfaces).


## 15. Telegram Mini App — a simple webapp inside Telegram, hosted on HTTPS

Use this when the product is a simple webapp (dashboard, form, feed, game, tracker) that should also live inside Telegram. A Mini App is NOT a separate app: it is the same web page, opened by Telegram in its webview. Build one webapp, one backend; Telegram adds the launch surface and the signed user identity. Sources (read 2026-12-29): Telegram Mini Apps docs `core.telegram.org/bots/webapps`, Bot API `core.telegram.org/bots/api`, Webhooks `core.telegram.org/bots/webhooks`.

**Shape — 3 parts, no more for a simple app:**
1. **Bot** — created in @BotFather (`/newbot`, username 5–32 chars, Latin/numbers/underscore, must end in `bot`, cannot be changed). BotFather creation is the ONE owner gate: only the owner can create the bot and receive the token. Name it at project start (§12.12), never discover it at ship time. Token = password: server env / Secrets Manager only, never in page code, repo, chat, or logs.
2. **Web page** — any stack that serves HTTPS (plain HTML/JS, Vite/React, Next.js). Load `https://telegram.org/js/telegram-web-app.js` in `<head>` BEFORE any other script; call `Telegram.WebApp.ready()` after render, `expand()` if full height is wanted. Use `themeParams` for colors so the page follows the user's Telegram theme; the same page must also work in a normal browser (no Telegram object = anonymous/demo mode, never a crash).
3. **Backend** — validates identity, stores data, talks to the Bot API. Same host as the page for a simple app (one deploy).

**Identity — the rule that decides correctness:**
- Client sends the RAW `Telegram.WebApp.initData` string to the backend on every authenticated call (header, e.g. `Authorization: tma <initData>`, never in a URL — URLs land in logs).
- NEVER trust `initDataUnsafe` — it is parsed but unsigned; anyone can forge any user id from a browser. Display-only.
- Server validation (per docs, "Validating data received via the Mini App"): parse the query string, drop `hash`, sort remaining fields alphabetically, join as `key=<value>` lines with `\n` = data-check-string; `secret_key = HMAC-SHA256(bot_token, key="WebAppData")`; accept only if `hex(HMAC-SHA256(data-check-string, secret_key)) == hash`. Also check `auth_date` freshness (reject >24h; 1h for sensitive actions) against replay. `signature` stays IN the data-check-string. Third-party validation without the token uses the Ed25519 `signature` field — only when a third party must verify.
- Store Telegram `user.id` as 64-bit (ids exceed 32 bits). No phone number, chat history, or location is available without an explicit user-consented request (`requestContact()` etc.) — design without them.

**Launch surfaces — pick per product, set in BotFather:**
- Main Mini App: BotFather → Bot Settings → Configure Mini App → Enable; opens from the bot profile and `t.me/<bot>?startapp` links (`start_param` arrives in initData).
- Menu button: `/setmenubutton` or `setChatMenuButton` — the default simple-app choice, always visible in the bot chat.
- Inline / keyboard buttons (`WebAppInfo.url`): per-message or per-chat launch. Keyboard-button launches are special: `initData` may be empty there and `Telegram.WebApp.sendData(data)` (≤4096 bytes, closes the app) works ONLY from a keyboard button — it arrives at the bot as a `web_app_data` service message.

**Bot updates — webhook vs long polling, choose once (they are mutually exclusive):**
- Simple app co-hosted with its web backend → **webhook**: `setWebhook` to an HTTPS URL on port 443/80/88/8443, TLS 1.2+, valid cert chain, IPv4; pass a `secret_token` and reject any POST without the matching `X-Telegram-Bot-Api-Secret-Token` header. While a webhook is set, `getUpdates` errors; switch back only via `deleteWebhook`.
- Bot on a VPS/container with no public endpoint, or local dev → **long polling** (`getUpdates`, timeout >0). No domain/cert/port needed. Never run both, never run two pollers on one token.
- Framework: grammY (TypeScript) or aiogram/python-telegram-bot — same choice either way.

**Hosting — HTTPS is mandatory, HTTP is test-environment only:**
- Default simple route: frontend + API routes on Vercel or Cloudflare Pages/Workers (free tier, automatic cert) — one URL serves the page, the API, and the webhook endpoint. Custom domain optional.
- Already have a server (Contabo pool): Docker + Caddy/nginx reverse proxy with a Let's Encrypt cert on 443.
- Local dev: a tunnel with a public HTTPS URL (cloudflared / ngrok) for the webhook + Mini App URL; long polling needs no tunnel for bot-only testing.
- After deploy, set the SAME production URL in all three places: BotFather Mini App URL, menu button, webhook. A localhost or tunnel URL left in BotFather at ship time is a defect.

**Shareable preconfigured instances (deep links):** to hand a user a ready-configured app/agent, store the config server-side and share `t.me/<bot>?startapp=<config_id>` — the `startapp` param is ≤512 chars, `[A-Za-z0-9_-]` only, so it carries an opaque ID, never raw config or PII. On launch, read `start_param` from validated initData, fetch the config by ID, bind it to the opener's Telegram id. Offer the share through the Telegram share sheet (`t.me/share/url?url=<link>&text=<text>`). A stateless prototype may base64url-encode a small non-sensitive config into the link instead — same UX, but label it prototype-only: anyone with the link has the config.

**Ship checklist (all verified live, not from config):**
1. Bot exists, token in secrets store, readback-verified; token never appeared in repo/chat/logs.
2. Page opens from the bot profile AND the menu button on a real phone; `ready()` fires; theme matches.
3. Backend accepts a real launch's initData and rejects a tampered one and an expired `auth_date` (test all three).
4. Webhook: `getWebhookInfo` shows the production URL, no pending backlog, no errors — or the poller is running and answering.
5. Browser fallback: the URL opened in a plain browser renders and degrades gracefully.
6. Bot commands (`/start`, core command) answer in the real bot chat, with a button that opens the Mini App.

**Lessons — learned the hard way (NeuroMonks, 2026-12-29; generic, apply to every Mini App build):**
1. **The data path is an API, not `sendData`.** `sendData` works ONLY from keyboard-button launches; menu-button and profile launches cannot deliver data through it. If the Mini App must submit anything, build the HTTPS endpoint + validated-initData path as the PRIMARY route from day one and treat `sendData` as an optional shortcut. A page that "works" in the keyboard flow while menu-button submissions silently go nowhere is the canonical failure.
2. **One shared server-side context across surfaces.** The bot chat and the Mini App are two windows on the same server-side state — one user record and one message history, keyed by Telegram user id, written by every surface (chat, Mini App, scheduled jobs). A Mini App that opens blank, forgets the user's earlier choices, or shows a different history than the chat is a defect: on open it fetches state (e.g. `GET /api/state` with initData) and restores selections, inputs, and history.
3. **Persona/variant visuals switch everywhere the persona appears** — hero animation included, not only the small avatar. If per-variant video is too expensive, recolor one loop per variant (CSS filter) and verify each variant visually.
4. **Prove the identity path end-to-end before saying "done".** Construct a correctly HMAC-signed `initData` for a synthetic user with the bot token and exercise the real production endpoints: valid signature → success, garbage signature → 401. A health endpoint returning 200 proves nothing about auth, storage, or the LLM path.
5. **Free-tier LLM model availability is per-account and shifts.** A model that answers on one API key can 404 for a newly created key ("not available to new users"), and "latest" aliases can 503 under load. Probe the exact production key against the exact model at setup time, and keep a tested fallback model name in config.
6. **Node bot templates do not run on edge runtimes as-is.** Filesystem-based session/i18n middleware and pino-style loggers break on Workers-class runtimes. Plan two entrypoints from the start — local runner vs edge entry (platform store such as D1/KV + console logger) — sharing only pure logic modules; porting after the fact costs a rewrite of the feature layer.
7. **Static-host visibility is a hosting decision, not an afterthought.** GitHub Pages on a free account serves only public repos. If the WebApp code must stay private, host it on Cloudflare Pages (or equivalent) from the start instead of discovering the constraint when the owner asks to make the repo private.
8. **Verify the deployed artifact, not the push.** After a Pages/CDN deploy, fetch the live URL with a cache-buster and grep for the new marker before reporting success; builds lag minutes behind the commit, and a green push response is not a live page.

## 14. Console gates — check the account switcher before calling it the owner's gate

- A store console (Play Console, App Store Connect, Cloud consoles) showing "no account / no access / turn on 2-step verification" under the signed-in personal account is NOT an owner gate until the browser's **account switcher** has been checked: the developer account is commonly owned by an organisation account that is already authenticated in the same browser. Switch to that account and continue. (DocsApp, 2026-12-29: two browser runs stopped at the personal account's missing 2SV while the organisation account that owned the developer account sat in the same browser's switcher; the app record was created minutes after switching.)
- Only when no account in the switcher reaches the console does the gate go to the owner — with the evidence of which accounts were tried.
- **The Google account chooser only lists accounts already on the device.** "Sign in with Google as X" fails when X is not a device account (DocsApp/Cloudflare, 2026-12-29: the Cloudflare account's Google identity was absent from the phone's chooser). Read the chooser's list before promising that route; fallbacks are the owner adding the account, the owner signing in himself in that browser, or an API-token route that skips the dashboard entirely.
- **Browser automation cannot paste.** Clipboard shortcuts and paste menus are blocked for the agent in the in-app browser, so never design a secret transfer as "copy in tab A, paste in tab B" with the agent driving. Transfers go: API token + secrets store (owner-approved), or the owner pastes after the agent prepares the exact field.

## 16. iOS — build and TestFlight (the Apple mirror of §9)

The iOS port of an Android app is a native Swift/SwiftUI build in the same repo (folder `ios/`), built entirely on GitHub Actions macOS runners — no local Mac is required for build, archive, or upload.

- **The one owner gate: an Apple Developer Program membership ($99/year) on the organisation's Apple ID.** TestFlight does not exist without it — no membership, no upload, no exceptions. Check for an existing membership first (App Store Connect access on any known account, account switcher rule §14 applies); if none exists, the membership enrolment is the owner's payment + identity step and is named at intake, not discovered mid-build.
- **One-time manual steps (account holder, web, like §9 step 6):** enrol; in App Store Connect create the app record once (name, bundle ID, SKU) — the API cannot create the first record; register the bundle ID. Everything after that is CI.
- **Signing and upload from CI:** an **App Store Connect API key** (key ID + issuer ID + `.p8`) is the only secret: create it in App Store Connect → Users and Access → Integrations, store it in Bitwarden SM `shared_infra` as `APPSTORE_CONNECT_API_KEY_P8` (+ ID/issuer as plain config), read it in the workflow at build time — the `.p8` never transits chat, logs, or the repo (§13 custody rules). Archive with `xcodebuild` + `-allowProvisioningUpdates` and the API key so CI manages certificates/profiles itself; export with method `app-store-connect`; upload with `xcrun altool --upload-app` or fastlane `pilot`. On Den's order the same secretsctl exception as §13 may move the key browser → store, never through chat text.
- **TestFlight flow:** uploaded build → Apple processing (minutes, build flips from Processing to Ready) → **internal** testers (team members, up to 100) install immediately, no review → **external** testers (up to 10,000, public link possible) need a one-time Beta App Review for the first build of a version. A build is live for testers only after it is assigned to a group; CI assigns the internal group automatically on upload.
- **Porting deltas — platform truth, never paper over them:** iOS is sandboxed, there is **no all-files access**: the Android "auto-list every document on the phone" home screen has no iOS equivalent. The iOS library = the app's own container + its iCloud Drive folder (visible in the Files app) + what the user imports via the document picker, the Share Extension, or the scanner. State this delta in the iOS PRD before building; do not ship an empty-grid home pretending otherwise. Scanner: **VisionKit document camera** (`VNDocumentCameraViewController`) — a system camera UI with edge detection and its own gallery import, launched directly like ML Kit on Android. OCR: **Vision** (`VNRecognizeTextRequest`), on-device and free. Signing: **PDFKit + PencilKit**. Any backend proxy (§13) is reused unchanged — same endpoint, same app-token header.
- Everything else in this skill applies unchanged: PRD first (§0), wireframes first with one image per wireframe, full per-screen capture inventory + §8 form comparison against the approved wireframes before calling the build done, release notes with every screen.

## 17. Agentic chat apps — storing messages and prompting the agent

For any app whose core is an LLM persona in conversation (chat bot, Mini App companion, agent inbox):

**Message storage**
- One server-side store per user, shared by EVERY surface (native chat, web/Mini App, scheduled jobs): a `messages` table (`id` autoincrement PK, `user_id`, `role` = `user`|`agent`, `text` hard-capped, `created_at`) plus a `users` row for durable per-user state (language, persona settings, counters, custom names). Every surface appends BOTH sides of every exchange, including messages a job sends — a surface that opens fetches state (`GET /api/state`) and renders the same history the other surfaces produced.
- Order is a one-line contract: fetch the last N with `ORDER BY id DESC LIMIT N`, reverse ONCE into chronological order. A second reverse anywhere else in the chain silently flips the whole history (NeuroMonks, 2026-12-30: the store reversed, the API reversed again, and the history arrived newest-first while looking plausible).
- Prompt context is NOT the history table. Keep a separate compacted context per user (e.g. the user's last few own messages, hard-capped ≈240 chars) and pass that to the model; the raw history is for display and audit, not for stuffing into prompts.

**Prompting the agent**
- **Identity lock in every conversational prompt:** "You are ALWAYS \<persona\>; \<name\> is the human. Write ONLY your own next message. Never speak as the human, never address the human by your own name." Without it, chat models role-flip and answer in the user's name (NeuroMonks, 2026-12-30: the monk replied *as* the user — "I am so sorry to hear that, Father Nikon").
- **Gender-neutral framing** of the user ("the person", "they") unless gender is actually stored: a hard-coded "he" makes the agent produce wrong forms of address and apologize for them.
- **Mode separation:** conversation is the default mode. Consequential or ritual output (a prayer, a booking confirmation, a payment text) is a separate mode entered only on an explicit request, a command, or a schedule — an ordinary message answered with the ritual output is a defect ("Wrong architecture, it has to be chat").
- **Output gate for content that must be exact** (scripture, legal text, quoted prices): accept generated text only if it contains a verbatim item from a whitelist; otherwise discard it and send a pre-verified template. An invented quote must be structurally unable to reach the user.
- **Language is sticky per user.** Store it; detection may CHANGE it only on an explicit signal (a language command, or script-specific marker letters). A message carrying no signal keeps the stored language — otherwise short messages flip the agent mid-conversation (NeuroMonks, 2026-12-30: the Ukrainian "Було важко" contains no Ukrainian-only letters and flipped the monk to English).
- **Per-user persona overrides are data, not prompt edits:** a user-chosen name for the agent lives in one column, is read at prompt-build time, and defaults to the built-in persona name.
- **Telegram initData validation must exclude the `signature` field.** Current Telegram clients send a third-party `signature` parameter that is NOT part of the data-check-string; a validator that only strips `hash` rejects every real user (401 → silent empty Mini App) while self-signed probes — which lack the field — pass. Strip both `hash` and `signature` before computing the HMAC, and make identity-path probes mimic the real client payload (extra fields included), not just the minimal one.
- **A deployed web page is verified by parsing its live script, not by grepping for marker strings.** A single syntax error in an inline script kills the whole page silently — no fetches, no error UI, a spinner that spins forever — while string checks still "pass". Before calling any web build live: fetch the served page, extract its script, and run a parser over it (`node --check`); repeat on the LIVE copy after every push, and prefer whole-block replacements over line surgery when editing HTML/JS.
- **Agent actions are declared tools, executed by the caller, with a deterministic backstop.** When a chat agent must DO something (unsubscribe the user, delete their history), declare it as an LLM function/tool with a precise "call this when…" description; the model returns the call, the server code executes the effect (the model never touches the store), then a short second turn produces the in-character confirmation. Two guards are mandatory: (1) intent detectors route the request to the tool-bearing path even when it also matches another route (a "stop praying" message contains the word "pray"), and (2) if the model answers in words but returns no call, the caller's detector executes the action anyway — an explicit user instruction must take effect even when the model only talks about it. Verify end-to-end against the store, not the reply text: after a stop request the DB row must show the subscription gone.
- **Intentions are inferred from the conversation, never collected as form fields.** A chat agent's standing "what to pray/care for" must come from the full chat history fed to the generator with an explicit "infer what weighs on them now" instruction — not from an input box, not from the last message overwriting a stored field, and not from a tool argument. A stored intention is only a hint for when no history exists.
- **Auto-compact long conversations (OpenCode pattern).** When a user's stored history passes a threshold (NeuroMonks: 40 messages), fold everything except the most recent ~12 into an LLM summary (≤80 words, factual), store the summary as the context, and delete the folded raw messages — never delete without a summary in hand. Run it on the product's heartbeat (the daily job) and after writes on the hot path; prompts then carry summary + recent raw history, so memory stays bounded as usage grows.
