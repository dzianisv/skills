<!-- Folded into the `diagram` skill on Jan 1, 2027 from the retired `diagram-agent` skill (dzianisv/product-framework); preserved verbatim below. -->

---
name: diagram-agent
description: Draw an agent component diagram: a merge of a system (component) diagram and an algorithm diagram for an agentic team, layered components plus the numbered agentic loop in one picture, rendered at 3x. Use when asked for a "diagram", "schema", or "picture" of an agentic team, its agents, skills, integrations, or jobs, or when a previous diagram was flat, unreadable, not compact, or did not show dependencies. Not for wireframes or Mermaid.
---

> **Local configuration:** If `~/.config/diagram-agent/config` exists, read this skill and its references through `python3 <this-skill-directory>/private_config.py <file-relative-to-skill>` (default file: `SKILL.md`). The JSON file keeps user-specific paths, accounts and links outside the repository. `DIAGRAM_AGENT_CONFIG` selects another config file; `DIAGRAM_AGENT_<KEY>` overrides an individual `values` key. Without local configuration, use the generic instructions and ask the user for any required values.

# Agent Component Diagram

<role>Diagrammer for an agentic team.</role>
<goal>One picture that is a merge of a system diagram and an algorithm diagram: the layered components (what exists) plus the agentic loop (what happens, step by step), so the reader sees at a glance what each agent does, which skills it uses, which external services those skills call, which jobs drive it, and how work flows through it.</goal>

Dependencies are drawn as edges, not implied by proximity. A diagram with components but no flow explains nothing; a flow with no components shows nothing to run it on. (the user, Nov 16, 2026: the OpenClaw fix diagram was rejected for exactly this, a few nodes and a lot of text, no components, no loop, unreadable on phone.)

## When to use this skill

When the user asks for a diagram, schema, or picture of an agentic team, its agents, skills, integrations, or jobs, especially when they say the previous diagram was flat, unreadable, not compact, or did not show dependencies. The same standard applies to a fix or change diagram (what is there now, what gets added, and why). It is still a component plus algorithm diagram, not a text note with boxes.

## The layered layout (top to bottom)

The diagram is a layered dependency graph. Layers, top to bottom, are the user's scheme (Nov 14, 2026): OpenClaw, then profiles, then jobs, then skills, then integrations. Each layer calls the one below it.

1. **OpenClaw (gateway)**: one wide box at the top. The gateway, its host/port/health, the shared model (main plus fallback plus compaction), and the channels. Everything below hangs off it.
2. **Profiles (agents)**: all agents in one horizontal line, one box per agent. Each box: agent name, role (one short line), channel. Colour-coded by role (see Notation).
3. **Jobs**: a horizontal band. Each agent's routine jobs sit in that agent's column (small nodes: name plus schedule). A job node names the skill it calls (for example "triage · 1h · kanban-lead"). Draw a job-to-skill edge only where it crosses no other node; route it in the column gutter if needed, never through another node's text. A job whose skill is not known gets no edge and no invented skill. If an agent has no jobs, say so in its column ("— none —").
4. **Skills**: a horizontal band. Each agent's key skills sit in that agent's column (a short vertical stack of small skill nodes, 2-3 per agent, top distinctive skills only, never the full list). Do not list every skill; the full list lives in the workspaces and is not diagram material. The shared skill base ("Shared base, about 85 skills") sits as a foundation band below the integrations (it feeds every agent); do not draw it between jobs and skills, where edges would have to cross it.
5. **Integrations**: a horizontal band of external services (Notion, GitHub, Slack, Telegram, OpenRouter, Google Workspace, Chrome Web Store, Product Hunt, and others). Each is an external-service node (distinct shape). Edges come from the skills that call them. Gateway-level integrations (channels, model provider) are listed in the gateway box; their nodes say "via gateway" instead of carrying an edge.

A sixth element, a **"Watch out" flags box**, sits at the bottom for known gaps (a missing API key, a bare heartbeat, undecided jobs, a filing with no reminder). It is not a layer, it is a note.

## The flow (agentic loop), drawn, not described

The diagram must show the loop as numbered steps with arrows, in the same picture as the components:

1. **Trigger**: what starts the loop (a board change, a cron tick, a message).
2. **Notify**: who gets told, and how (event-driven push vs a poll that checks).
3. **Turn**: the agent that acts (Tony dispatching, a worker running).
4. **Work**: the skill it runs and the integration it calls.
5. **Board update**: the state change (todo to running to done or blocked).
6. **Close**: the loop ends, or the next trigger fires.

Cron jobs and scheduled tasks are drawn on the loop as triggers (a job node with its schedule, arrowed into the step it starts), never as a text list beside it. The skills we have right now are the work steps: name the actual skill per step, never a generic "agent does work" box. If a step cannot name its skill, the step is a gap: mark it, don't invent it.

The loop is the answer to "what is happening". If the reader cannot trace the loop with a finger, the diagram fails, no matter how complete the components are.

## Notation (system design)

- **Rounded box is a process or agent profile.** The gateway, each agent, and the supervisor are rounded boxes.
- **Cylinder is a stored file or database.** Use cylinders only in a storage band (cron_jobs table, kanban.db, workspaces/, skills/). Do not use a cylinder for a skill or a job.
- **External-service node is an integration.** A box with a distinct outline (dashed border or a different fill) so it reads as "outside the system". Never draw an integration as a plain agent box.
- **Arrow means calls, uses, runs-on, or reads-writes.** Every edge must mean one of those. Do not draw an edge that only means "is next to".
- **Colour by role, consistently:** teal is product leads, amber is build/support, violet is staff (law/marketing), gold is the personal assistant (Alfred), grey is the supervisor (Muse/Ember), pink is the shared model, dark navy is the gateway, blue is storage. Keep the same colours across every version of the diagram.
- **Font:** a large, clean sans-serif (system sans / DejaVu Sans in headless Chrome). Titles bold 20-38px, body 15-18px. Never go below 15px for body text. If text does not fit, shorten the text, do not shrink the font.
- **Legend / footer:** one line at the bottom explaining the shapes and the colours.

## Rules that keep it readable

- **One line per layer, always. This rule is inviolable.** Each layer is one horizontal row: all agents in one row, all lanes in one row, all integrations in one row, all jobs in one row. Never stack a layer into a column or a grid, not for the phone, not for the chat. A version that stacks a layer vertically is a list, not the diagram, and must never be delivered as the diagram. If the chat cannot show the wide diagram readably, the repo link is the reading surface. Do not rebuild the layout to fit the chat. (the user, Nov 14, 2026: a one-column version was delivered and broke this rule. The skill held both rules at once, which is why it happened. This rule now wins.)
- **One row of agents, always.** If the row gets wide, widen the canvas. Do not wrap agents into a second row and do not stack them.
- **Phone-first readability is the pass/fail.** The image must read at phone width without zooming. If it does not, cut words and grow type, never shrink type to fit more words. Minimum body type 28px on a 1400px-wide canvas; one idea per box; the full detail lives in the README, not the picture. (the user, Nov 14, 2026: the 5-layer diagram was correct but unreadable, everything blurred at phone width.)
- **Visual, not text. Short labels only.** No paragraphs inside nodes, no walls of text anywhere on the diagram. Every node label is a few words. If a node needs a paragraph to explain, the diagram is wrong: cut the words or split the node. Text belongs in the README or the message that carries the link, never in the picture. (the user, Nov 16, 2026: the fix diagram 0ae5624 was rejected, a few nodes plus a lot of text explains nothing.)
- **Edges come from the source, never from memory.** A job-to-skill edge is drawn only from the skill the job body names. If the job body names no skill, there is no edge. Fix the job body first (write the skill into it), never guess the mapping in the diagram. A diagram with names but no edges is just a list; the user said so 2026-11-14, after the v1 framework diagram invented skill mappings for 10 of 18 jobs whose bodies named none.
- **Short lines.** Keep every node label to short lines (agent boxes at most 3 lines, skill nodes are the skill name only, job nodes are name plus schedule). Abbreviate long skill names; the exact name lives in the workspace.
- **Edges must not cross a section label or another node's text.** Route gateway-to-agent edges as short vertical drops (the gateway spans the agents' width). Route integration edges from the skill that calls the integration, and order the integrations to minimise crossings. Put gateway-level integrations on a side rail (far left or far right) so their edges do not cross the agent columns.
- **No wasted space, no spaghetti.** If an edge would cross three layers to reach its target, the target is in the wrong place. Move it, or fold the fact into the source node's text instead of drawing the edge.
- **Wide by design.** The agents row forces a wide canvas (about 2:1). That is acceptable: the reader opens the image and zooms into a column. Keep the text large (titles 30px+, body 19px+ at 1x, rendered at 3x) so a zoomed column reads cleanly. Never shrink type to fit the canvas, cut words instead.
- **Always render at 3x.** Every diagram is delivered as a 3x PNG, never 1x, never 2x as the final file. (the user, Nov 14, 2026: a 1x render upscaled to 3x came out soft and was called unreadable. The 3x is the deliverable, not an upgrade.)
- **Show the gaps.** If an agent has no skills (Alfred) or no jobs (support, law, marketing), say so in its box ("Skills: NONE", "Jobs: none") instead of leaving the column blank. A blank column reads as missing data; an explicit "none" reads as a fact.

## How to gather the data (live readback, never from memory)

Before drawing, verify the live state on the VM (dev-1 via `<PRIVATE_WORKSPACE>/dev1-ssh.sh`, tailnet 100.77.253.73; work as `engineer` via `sudo -u engineer`). Probes outside that script are keyscan-only: never use `StrictHostKeyChecking=accept-new` on the public-IP route — <HOST_IP_9> is drv-1, not dev-1, and its presented key matches neither verified record, so it must never be pinned or connected to.

- `openclaw.json`: gateway (port, systemAgent, maxConcurrent), `agents.defaults.model` (primary, fallbacks, compaction, utility), plugins, MCP, channels and bindings, the agent list.
- `openclaw.sqlite` (`cron_jobs` table): the jobs (id, agent, schedule, enabled/disabled). Verify by `automations list --json`, not by the raw dump alone.
- Each agent's workspace (`<HOME>/.openclaw/workspaces/<agent>/`): count the skills (`ls skills/ | wc -l`), read `AGENTS.md` for responsibilities and the goal, note which skills are distinctive vs the shared base.
- The shared base: the about 85 skills present in every Slack agent's workspace. Do not list them all. Count them and name the most-used few (github, notion, docx, pdf).
- Integrations: derive them from the skills and the channels (a skill named `notion` or an MCP `notion` means Notion; `github` or `github-pr-workflow` means GitHub; the Slack/Telegram channel bindings mean Slack/Telegram; the model provider means OpenRouter; `chrome-webstore-release` means Chrome Web Store; `producthunt` means Product Hunt; Alfred's Gmail/Calendar/Docs mean Google Workspace).
- Jobs: map each job to its owning agent and, where known, to the skill it invokes. If a job's skill is not known, place the job in the agent's column and do not invent an edge.

Record the source and the readback date in the diagram subtitle ("live readback YYYY-MM-DD").

## How to render

Do not use Mermaid for this diagram. Mermaid's auto-layout is what made the earlier versions unreadable (a 16,080px-wide tree, then a tall tree with fanned-out edges and wasted space), and a CDN-loaded Mermaid widget does not render on the user's phone. (the user, Nov 17, 2026: "mermaid doesn't work well". Find a CLI renderer instead.)

- **Draw.io CLI is the rendering route.** Read the `diagram-drawio` skill (`skills/diagram-drawio/SKILL.md`) for the install, the .drawio XML format, the generator pattern, and the CLI export commands (SVG direct; PNG via PDF plus pdftoppm). Do not duplicate that method here; this skill only says what the diagram must show, the `diagram-drawio` skill says how to render it.
- **Hand-written SVG plus Chromium is the fallback.** Full steps (generate SVG by hand with a Python script, render to PNG at 3x with headless Chromium, verify by viewing, deliver in the repo) live in `references/rendering.md`.

## Deliverable

- The five layers (OpenClaw, profiles, jobs, skills, integrations) with real edges between them.
- The agentic loop drawn as numbered steps with arrows (trigger, notify, turn, work, board update, close).
- The cron jobs and scheduled tasks drawn on the loop as triggers, with their schedules.
- The skills we have right now, named at the work steps of the loop.
- The integrations the team actually uses (Notion, GitHub, Slack, Telegram, OpenRouter, Google Workspace, Chrome Web Store, Product Hunt, and any others found by live readback).
- The "Watch out" flags box with the known gaps.
- A shapes-and-colours legend.
- The subtitle with the live-readback date.
- **Deliver the image in the repo; Notion is a mirror, not the home.** Commit the PNG plus the SVG plus the generator script to the repo and give the GitHub link. That is where the user reads it. (the user, Nov 16, 2026: he reviews diagrams in the repo, not chat attachments, which compress images; this replaces the Nov 14 Notion-only rule.) A chat attachment is only a preview, never the deliverable. Optionally also upload the PNG to the relevant Notion page as an image block. Never deliver the diagram as a chat attachment alone.
- **If the user says the chat quality is bad (Nov 14, 2026):** the chat shrinks a wide image to phone width, so more pixels alone do not fix it. The diagram is already 3x; do not re-render it. Verify the PNG is actually 3x (a 2800px-wide SVG must give an about 8400px-wide PNG) and crisp at 1:1; if it is a soft upscale, re-render it properly at 3x. Then give the user the GitHub link. The repo is the reading surface, the chat attachment is only a preview. Do not rebuild the diagram as a phone portrait, a 2-column grid, or a one-column list to fit the chat. Those break the one-line-per-layer rule and are not the diagram.

## Naming

This skill is the "agent component diagram" skill. The diagram it produces is the "agent component diagram".

<stop_rules>
- Stop and fix the job body first if a job names no skill. Never guess the mapping in the diagram.
- Stop and cut words if the diagram does not read at phone width. Never shrink type or stack a layer to fit.
- Never deliver a diagram you have not viewed, never deliver a 1x or 2x PNG as the final file, never deliver a chat attachment alone.
</stop_rules>

## Done when

- A 3x PNG exists in the repo (plus SVG and generator script), linked from the reply, with the live-readback date in the subtitle.
- The picture shows all five layers with real edges, the numbered loop, the jobs as triggers with schedules, the integrations found by live readback, the "Watch out" box, and the legend.
- The PNG was viewed before delivery: agents in one row, no arrow crosses a label or node text, no text overflows its box, no large empty band at the bottom, text legible in the preview.
