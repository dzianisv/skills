<!-- Folded into the `diagram` skill on Jan 1, 2027 from the retired `diagram-drawio` skill (dzianisv/product-framework); preserved verbatim below. -->

---
name: diagram-drawio
description: "Build a draw.io (diagrams.net) diagram in XML and render it with the draw.io CLI — headless, no Mermaid."
---

> **Local configuration:** If `~/.config/diagram-drawio/config` exists, read this skill and its references through `python3 <this-skill-directory>/private_config.py <file-relative-to-skill>` (default file: `SKILL.md`). The JSON file keeps user-specific paths, accounts and links outside the repository. `DIAGRAM_DRAWIO_CONFIG` selects another config file; `DIAGRAM_DRAWIO_<KEY>` overrides an individual `values` key. Without local configuration, use the generic instructions and ask the user for any required values.

# diagram-drawio

Build diagrams as `.drawio` files and render them from the command line.
Mermaid does not work well: its auto-layout makes wide unreadable trees,
and a CDN-loaded Mermaid widget does not render on the user's phone (the user,
Nov 17, 2026). Draw.io Desktop has a real CLI export that works
headless on this VM. This skill is the canonical place for the method —
do not duplicate it in another skill; point here.

## When to use this skill

When the user asks for a diagram, a schema, or a picture of a system, a team,
skills, jobs, or dependencies — and whenever a diagram must be built and
rendered from the command line instead of by hand in a browser.

## Install on this VM

apt CANNOT install draw.io here. The VM's apt sources lack `libxtst6`
and `libsecret-1-0`, and `apt-get update` stalls — do not retry it.
Instead:

1. Download the amd64 `.deb` from the drawio-desktop GitHub releases
   (latest verified: v32.6.10).
2. Extract it, do not install it: `dpkg-deb -x drawio-amd64-32.6.10.deb <PRIVATE_WORKSPACE>/drawio/`
   The binary is `<PRIVATE_WORKSPACE>/drawio/opt/drawio/drawio`. All shared
   libraries resolve (`ldd` shows 0 missing).
3. `xvfb`, `libasound2`, `libgbm1`, `libnss3` are already installed.
   Every export must run under `xvfb-run -a` with `--no-sandbox` —
   Electron needs a display even for CLI export.

## The .drawio XML format

A `.drawio` file is XML: `mxfile` > `diagram` > `mxGraphModel` > `root`
> `mxCell`. Two root cells are always first: `<mxCell id="0"/>` and
`<mxCell id="1" parent="0"/>`. Every other cell hangs off `parent="1"`.

- **Vertex (a box):** `vertex="1"`, a `style`, and a child
  `<mxGeometry x=".." y=".." width=".." height=".." as="geometry"/>`.
  Style: `rounded=1;whiteSpace=wrap;html=1;fillColor=#dae8fc;strokeColor=#6c8ebf;`
  Colour a box by its kind (blue = global, green = per-session,
  red border = duplicate/problem, yellow = names no skill).
- **Edge (an arrow):** `edge="1"`, `source="<id>"` and `target="<id>"`,
  and a child `<mxGeometry relative="1" as="geometry"/>`.
  Style: `edgeStyle=orthogonalEdgeStyle;rounded=0;html=1;` (see §Edges).
- **Multi-line labels:** put `<br/>` in the value and set `html=1`.
  Bold with `<b>`, small grey text with `<font color="#555555">`.

Minimal working example — two boxes and one edge (verified to render):

```xml
<mxfile host="app.diagrams.net" agent="drawio">
  <diagram name="Page-1" id="p1">
    <mxGraphModel dx="800" dy="500" grid="1" gridSize="10" guides="1" tooltips="1" connect="1" arrows="1" fold="1" page="1" pageScale="1" pageWidth="827" pageHeight="1169">
      <root>
        <mxCell id="0"/>
        <mxCell id="1" parent="0"/>
        <mxCell id="a" value="Skills" style="rounded=1;whiteSpace=wrap;html=1;fillColor=#dae8fc;strokeColor=#6c8ebf;" vertex="1" parent="1">
          <mxGeometry x="40" y="40" width="120" height="60" as="geometry"/>
        </mxCell>
        <mxCell id="b" value="Jobs" style="rounded=1;whiteSpace=wrap;html=1;fillColor=#d5e8d4;strokeColor=#82b366;" vertex="1" parent="1">
          <mxGeometry x="280" y="40" width="120" height="60" as="geometry"/>
        </mxCell>
        <mxCell id="e" value="uses" style="edgeStyle=orthogonalEdgeStyle;rounded=0;html=1;" edge="1" parent="1" source="b" target="a">
          <mxGeometry relative="1" as="geometry"/>
        </mxCell>
      </root>
    </mxGraphModel>
  </diagram>
</mxfile>
```

## Build it with a generator, never hand-write the XML

Write a Python generator (standard library only) that reads live-readback
data and emits the `.drawio` file. Keep the generator next to the
diagram in the repo. Compute positions from the layout (grid, columns,
rows); never place boxes by hand.

Escape the WHOLE label once for the XML attribute — `&`, `<`, `>`, AND
the double quote `"`:

```python
import xml.sax.saxutils as sax

def esc(s):
    # Escape a value for an XML attribute: & < > and the double quote.
    # The whole label is escaped ONCE here; callers pass raw HTML.
    return sax.escape(s, {'"': '&quot;'})
```

The double quote is the one that breaks the file. A bare `color="#..."`
inside a `value="..."` makes the XML not well-formed, and draw.io
silently renders only the cells before the break — the rest of the
diagram just disappears, with no error. Validate the output parses
(`python3 -c "import xml.etree.ElementTree as ET; ET.parse('out.drawio')"`)
before rendering.

## Render

Draw.io binary: `<PRIVATE_WORKSPACE>/drawio/opt/drawio/drawio`.

- **SVG (works):**
  `xvfb-run -a <drawio> --no-sandbox --export --format svg --all-pages -o out.svg in.drawio`
- **PNG — do NOT use direct `--format png` on a large diagram.**
  The renderer process crashes ("Renderer process gone"). Use PDF,
  then convert:
  `xvfb-run -a <drawio> --no-sandbox --export --format pdf --crop --all-pages -o out.pdf in.drawio`
  then `pdftoppm -png -r 200 out.pdf page`
  (one PNG per diagram page, ~5000px wide — the 3x-equivalent
  deliverable). `--crop` matters: without it the diagram is tiled
  across several PDF pages instead of one page per diagram page.

## Edges

- **Bipartite graph (jobs → skills, many edges):** orthogonal routing
  (`edgeStyle=orthogonalEdgeStyle`). Straight lines were tried and
  produced unreadable spaghetti; orthogonal routing keeps each edge on
  a shared vertical channel, which reads as a bus.
- **Sweep / broadcast (one node → many targets):** route via one
  horizontal bus below the source row, with explicit waypoints, so the
  lines never cross other boxes. Waypoints live in the edge geometry:
  ```xml
  <mxCell id="e1" style="edgeStyle=orthogonalEdgeStyle;rounded=0;html=1;" edge="1" parent="1" source="a" target="b">
    <mxGeometry relative="1" as="geometry">
      <Array as="points">
        <mxPoint x="315" y="230"/>
        <mxPoint x="970" y="230"/>
      </Array>
    </mxGeometry>
  </mxCell>
  ```
  The first point sits below the source's centre, the second above the
  target's centre, both on the bus line.

## Harness maps — sessions, jobs, skills (the user's layout, 2026-11-19)

Two diagram shapes map this Muse harness. Both are monochrome:
**white page, black lines** — `background="#ffffff"` on the
`mxGraphModel`, `fillColor=#ffffff`, `strokeColor=#000000`,
`fontColor=#000000` on every cell. The dark version (black page,
white lines) was built first and the user rejected it as unreadable
(2026-11-19); light is the default for these maps, no accent colours.

- **Session → job → skill map** (`diagrams/sessions-jobs-skills/` —
  supersedes the two-column `session-jobs-map`): one column per actual
  session (Main, AgentPod, VibeBrowser), every job and every skill
  drawn out — never a `${project}` template column. Rounded header box on top. Under it, one row per job: the
  job box at the column's left edge, the job's action as a plain text
  label UNDER the job box ("Push the main session to run
  /exec-unblock", "Runs /eng-manager in isolated session"), and the
  skill box offset right and down from the job. One orthogonal arrow
  per job: out of the job's bottom, horizontal run, into the TOP of
  its skill box. A skill that invokes another skill (eng-manager →
  eng-workflow) chains one more offset step the same way.
- **All-skills inventory map** (`diagrams/all-skills-map/`): one
  column per group, rounded group header, skill-name boxes stacked
  under it, plus a title line with the total count. The inventory is
  read live from the `name:` field of every `SKILL.md` frontmatter in
  `<PRIVATE_WORKSPACE>/custom-skills/` and `/opt/muse/skills/` — never typed
  by hand. The generator asserts the placed set equals the live
  inventory exactly and fails otherwise; grouping is a fixed
  name→group dict in the generator, and an ungrouped new skill must
  fail the assert, not silently drop.

Chat-preview gotcha: re-sending a re-rendered PNG under the same
filename can show the user the OLD image (client cache). Deliver a changed
render under a new filename (e.g. `-light.png`), and prove the theme
by pixel, not by eye: PIL corner pixel of the PNG must be
(255, 255, 255).

## Verify and deliver

- Read the PNG back and check: every box is there, no edge crosses a
  label or another node's text, no text overlaps, no large empty band.
  Fix the generator and re-render; do not ship a diagram you have not
  looked at.
- Deliver in the repo: commit the `.drawio` source + the generator +
  the PNG(s) + the SVG (+ PDF) and give the GitHub link. That is where
  The user reads diagrams. A chat attachment is only a preview, never the
  deliverable.

First diagram built this way: `diagrams/skills-jobs-map/` (2026-11-17,
commit 55b96c2; removed 2026-11-19, superseded by the two maps below).
Harness maps (2026-11-19):
`diagrams/sessions-jobs-skills/` (3 sessions, 9 jobs) and
`diagrams/all-skills-map/` (136 skills: 78 custom + 58 system), each
with its own `generate.py`.
