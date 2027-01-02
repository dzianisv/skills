---
name: diagram
description: "Build any diagram for Den — system/component, sequence, flow, ER. Load on EVERY diagram request, before drawing. Carries Den's standing diagram rules (2026-11-28): end-state design only, repo + code path on every node, colored ownership frames, one canonical home per diagram, rendered PNG delivery."
---

# Diagram — Den's rules

Load this skill before drawing any diagram. Every rule below is a correction Den made on 2026-11-28 (full-system design session) or earlier. Violating one is a known, repeated mistake — check the finished render against the checklist at the end before delivering.

## 1. A design diagram shows how it HAS TO BE

- The diagram is the **end state** — the agreed design. Components the plan abolishes do **not** appear at all: no "retires" notes, no "(target)" tags, no "today" annotations. A retiring service drawn with a note is still a violation.
- Current state belongs in migration text (as source data), never in the design picture.
- Before drawing, list the owner's stated decisions for the domain (from his instructions and memory) and make **each one visible** in the diagram. Verify the diagram against **his directives**, never against a checklist generated from the diagram or design itself — a self-generated gap list is how covered-looking misses happen (2026-11-28: the Supabase exit and the webhook's home both read "covered" and were absent).

## 2. Every node is annotated — uniform format, no exceptions

Three lines per node:

1. **Bold service name.**
2. `repo_name · path/to/service/code` — the repo and the folder or file where the service is defined. This line is mandatory on **every** node, including externals and databases:
   - External party → its integration point: the repo + path in our code that talks to it.
   - Database → the repo + schema/manifest path that defines it.
   - Not-yet-built service → its repo + the design doc that defines it.
3. Hosting: cluster + namespace + service + port, or Cloudflare Pages project, or "runs with the agent (stdio)".

Facts for lines 2–3 come from the code and the live cluster read **in this episode**, not from memory or an earlier diagram.

## 3. Frames group by ownership, colored consistently

- **Blue frame** (fill `#dbeafe`, stroke `#2563eb`): shared platform services — repo `VibeTechnologies/platform`.
- **Yellow frame** (fill `#fef9c3`, stroke `#ca8a04`): CryptoPayments deployments — **all** of them, every hosting side: the k8s namespace parts AND the Cloudflare parts (Pages site, Pages Functions, MCP). A service split across hostings still gets ONE frame.
- Each product gets its own frame; external parties get one uncolored frame; tenant plane its own frame.
- Same colors mean the same owner in every diagram.

## 4. Standing architecture the diagrams must reflect

- Payment providers are **separate services outside the platform service**, treated the same way: Stripe (external) and the CryptoPayments service (own repo, own namespace `cryptopayments`). The platform service is never drawn containing a payment provider.
- The platform service holds exactly **two callback handlers** — Stripe (entry `pay.agentlabs.cc/stripe/webhook`) and crypto (entry `pay.agentlabs.cc/crypto/...`). Both handlers update DB records; LiteLLM budget apply happens only on the topup paths (post-commit, Stripe `stripeHandler` + crypto `completeCryptoPayment`, platform #569 / PR #575), via the admin/API litellmApply paths, and via the reconciler budget pass; webhook tier-budget apply for plan events is pending product decision — draw the DB edge for both handlers, and a LiteLLM edge only where the code path applies it.
- One Stripe webhook, on `pay.agentlabs.cc`. Payments surface = `pay.agentlabs.cc`; do not re-home payment endpoints onto a product host, and do not argue an owner's placement decision — apply it.
- Accounts: one accounts table in the platform service for both products. No per-product billing service exists in the design.

## 5. One canonical home per diagram

- A diagram lives in exactly **one** document (the full-system design lives in `docs/README.md`). Other docs link to it; they never embed a copy.
- After editing docs, verify no duplication: hash every mermaid block across the doc set — zero duplicate blocks/sections.
- When the owner corrects the model, update the diagram **and** its home doc in the same pass.

## 6. Presentation — compact, readable, rendered

- Diagram types only: **component/system, sequence, flow**. Data model = a Mermaid **ER diagram only**.
- Keep labels short; prose goes in the doc text, not in nodes. Edge labels only for essential semantics (callback, updates, API).
- Font: clean sans via the init header — `fontFamily: "Helvetica Neue, Arial, sans-serif"`, `fontSize: "15px"`, white background, dark text (`#111111`), line color `#445566`.
- Deliver a **rendered PNG**, never raw mermaid in chat (Den's client renders raw mermaid with an orange subgraph tint — unreadable). White background, scale 2 (3 when dense).
- Renderer recipe (recreate if wiped): `~/workspace/tmp/mermaid-render/` — `npm i @mermaid-js/mermaid-cli`, `PUPPETEER_SKIP_DOWNLOAD=1`, `puppeteer-config.json` pointing at the cached chrome with `--no-sandbox`; run `mmdc -i in.mmd -o out.png -b white --scale N --puppeteerConfigFile puppeteer-config.json`. Put the §6 init header as the first line of every `.mmd`.
- Gotcha: parentheses `( )` inside **edge labels** break the mermaid parse — keep edge labels free of them. `<br/>` and `<b>` inside node labels are fine.
- **Read the rendered PNG back before delivering.** A render you have not looked at is not delivered.

## 7. Pre-delivery checklist (every item failed at least once on 2026-11-28)

- [ ] End state only — nothing abolished is drawn, no transitional annotations.
- [ ] Every owner's directive for the domain is visibly reflected.
- [ ] Every node carries repo · code path (line 2) and hosting (line 3).
- [ ] Frames: blue = platform, yellow = all CryptoPayments deployments (k8s + Cloudflare), products separate.
- [ ] Payments drawn as separate providers; two handlers; DB edge each; LiteLLM edge only on the topup / admin / reconciler paths that actually apply it.
- [ ] One canonical home; no duplicate copy in any other doc.
- [ ] Rendered PNG on white, current font settings, visually read back, compact enough to read on a phone.

## 8. Folded skills (Jan 1, 2027)

Two diagram skills were folded into this one on Jan 1, 2027 and deleted as standalone skills; their full text is preserved in `references/`:

- `references/diagram-agent.md` — the agent component diagram: layered component + agentic-loop diagrams of an agent team (layers, loop, notation, live-readback data gathering). Its rendering fallback is `references/diagram-agent-rendering.md` (hand-written SVG + Chromium).
- `references/diagram-drawio.md` — the draw.io CLI method: .drawio XML format, generator pattern, export commands. This is the rendering route the agent diagram uses.

This skill's rules (§1–§7) govern Den's design diagrams; the folded references govern the agent-team diagram and the draw.io render method.
