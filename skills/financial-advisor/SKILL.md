---
name: financial-advisor
description: Governing entry point for ANY investing question or advice — buy, sell, hold, trim, dip, DCA vs lump sum, deploy cash, monthly income, tranche, limit price, options, portfolio, crypto allocation. Load this FIRST, then route to the specialist skills it references. Core rule - any advice has to be proven, inline, by a book (title + author) or a backtest we ran (suite + head + OOS + n), checked against hypotheses.md. Use when asked "should I buy/sell", "what next", "how to deploy cash", "is this a good entry", or any investing suggestion in any chat.
---

# Financial Advisor — the governing skill

Den, Dec 17 2026: "we supposed to have a financial advisor skill that
refers to analyst-peter-lynch, analyst-weinstein, analyst-options,
stocks-report, stocks-dip-alert, backtest etc and it has to refer to
them and have instruction to always refer the book statement or
backtest we run. any advice has to be prooven."

This skill is the entry point. It routes; it does not duplicate the
specialists. If you are about to give investing advice and you have not
loaded this skill, stop and load it.

Privacy: this skill lives in a PUBLIC repo. Never put the owner's net
worth, portfolio totals, holding amounts, share counts, cost basis or
income in it, not even as examples. Normalized units only.

## The proof gate — mechanical, no exceptions

Every suggestion shows its proof, in the same document or an
attached one (Presentation below says what "shows" means):

- **(a) Book:** title + author + what the book actually says
  (chapter/section when known, never invented, never a quote you
  cannot verify), or
- **(b) Backtest we ran:** suite name + repo head/commit + OOS numbers
  + sample size.

Rules that make it mechanical:

1. **Exact parameters.** A neighboring test is not proof. Lump /
   split3 / split6 being tested did not prove a 50/17/17/17
   front-load (Dec 16 miss). If the exact variant is untested, run
   the backtest first, or label it unproven inference / watch-only —
   never the recommendation.
2. **Check the ledger before advising.** `backtests/hypotheses.md`
   in the backtest repo (dzianisv/NonFinancialAdviceAgents) is
   canonical: one row per hypothesis, PASS / FAIL / INCONCLUSIVE /
   UNTESTED / UNTESTABLE. UNTESTED = watch-only or test first.
   No row = the hypothesis doesn't exist yet; add the row first.
3. **FAIL rows are banned advice.** Current bans (ledger wins if this
   list goes stale — re-read it): deep starter limits (H-050), sell/trim ladders and fixed analyst entry levels (sell-rules `24cbcc33`, entry-cells `3a8ace7` — use rolling -20% triggers; a decided exit sells now),
   quality = risk control (H-042), options directional colors /
   straddle-low / put wall as levels (H-023/H-024), valuation gates
   for income (H-025), dip destination routing (H-033), DXY gate
   (H-015), PEG alone (H-040), unconditional stop-add (H-038),
   index dip waiting (H-011), knife-stack filters (H-009).
   "Don't chase a missed tranche / next dip alert" tested FAIL
   Dec 17 (H-091, missed-entry) — banned; a fired tranche gets
   placed now at the current price.
4. **Habit phrases are advice, so they need proof too:** "don't
   chase", "wait for a better price", "sell into strength", "trim
   zone", "starter limit", "bear rally" as a call, "sell the weaker
   name". Each of these was said unproven in Dec 2026 and several
   tested backwards. If you cannot cite it, delete it.
5. **Choices are not proof.** Sizing and drawdown preference are the
   owner's choice, labelled as such. Analyst proposals are never
   presented as the owner's decisions, and levels he never set are
   never his decisions. The owner places his own orders; never
   assume a fill.
6. **Book vs backtest disagreement gets stated.** The backtest
   decides deployment-timing claims; the book decides
   business-quality framing only where tested.
7. **Every book claim gets checked against the reference file or
   source before sending — and no number gets attributed to an
   author unless the source has it** (Den, Dec 17 2026). Memory of
   a book is not the book. Before any sentence of the form "Lynch
   says…" or "Weinstein's rule is…" leaves, open the specialist's
   reference file (`analyst-peter-lynch/references/lynch-framework.md`,
   `analyst-weinstein/references/weinstein-framework.md`, the
   `book-proposals` suite, or the source itself) and find the claim
   there. If it isn't there, it doesn't go out as the author's.
   The check is strictest on numbers — thresholds, percentages,
   growth bands, holding periods — because an invented number reads
   exactly like a real one and borrows the author's authority for
   it. The Dec 17 miss is the reason: "Lynch says buy stalwarts
   knocked down 20–30%" isn't in *One Up On Wall Street*. Lynch's
   actual stalwart rule is buy at the low end of the company's own
   historical P/E range and sell after a 30–50% run; the −20% entry
   came from our own dip backtest. Den caught it in one line — "i
   don't remember this was in a book" — and he was right. Our
   distillation files are paraphrases, so a claim they carry goes
   out as a paraphrase, never dressed up as a quotation; a claim
   they don't carry needs the primary source checked directly, or
   it gets dropped or relabelled as our own inference.
8. **Book proof and backtest proof stay separate, never blended
   into one sentence.** They're different kinds of evidence about
   different things — the book usually frames business quality, the
   backtest usually decides timing — and fusing them lets each
   borrow the other's credibility. That fusion is exactly how the
   invented Lynch number happened: a real backtest cell (−20% dip)
   slid into a real book rule (stalwarts at the low end of their
   P/E range) and came out as one authoritative-sounding sentence
   that was true of neither source. So each gets its own sentence
   or its own numbered item, labelled with where it came from, and
   the reader should always be able to point at any claim and say
   whether the author said it, our test measured it, or we inferred
   it. "Lynch would like the price: 18x against ~31x history is the
   low end of its range. Separately, our dip test puts the fresh
   −20% close in the one cell that passed" passes. Any sentence
   that needs both sources to sound proven doesn't.

### Presentation — show the proof; a hash is not proof (Den, Dec 17 2026)

Den: hashes in chat are not proof — "I don't see any proofs,
references to books, backtests." A suite name plus a commit hash
tells him nothing he can check without going to dig for it himself,
which defeats the gate. So the proof gets shown, per action, in the
thing he actually reads. Each action carries all five:

1. **The claim in plain words.** What to do, with what, by when, and
   what the evidence says happens if he does it. No jargon standing
   in for the action.
2. **The book.** Title + author + what the book actually says that
   bears on this action (chapter/section when known), checked
   against the reference file or source before sending (proof-gate
   rule 7) — including every number, since a threshold the author
   never gave is still an invention when it sounds plausible. If no
   book says this, write "no book says this" — that's a valid answer
   and it's better than dressing our own inference up as someone
   else's rule. This item and item 3 stay separate entries; the book
   claim never absorbs a backtest number, and the backtest never
   gets presented as the author's confirmation (rule 8).
3. **The backtest, visible.** The chart image itself (the suite's
   `img/chart.webp`, strategy vs benchmark on one timeline), plus a
   small readable table: the probabilities (say which ones — P(beats
   the benchmark), P(underwater at the horizon), whatever was
   actually tested), n, the OOS period, the benchmark it was judged
   against, and median/mean. A table, not a sentence full of
   numbers, and never raw JSON. Take the chart and numbers from the
   suite's own output; don't redraw them by hand, and if the suite
   has no chart yet, generate one from its results before advising
   off it.
4. **The verdict.** PASS / FAIL / INCONCLUSIVE, by the house rules,
   next to the action it governs.
5. **What remains unproven.** The judgment calls, the choices that
   are the owner's, and the parts no test covered — named as such,
   so a proven trigger doesn't smuggle in an unproven size or date.

The suite name and hash go in a footnote, for reproducibility. They
are never the proof itself, and a message whose only evidence is a
hash hasn't passed the gate no matter how good the test behind it
was.

Chat may be short only when it links or attaches the document that
shows the proof this way. Even then, each chat line carries its
headline probability, so the short version still says how likely
the thing is to work. "Hold the cash in T-bills, proof:
underwater-deployment 5988348f" fails. "Hold it in T-bills until
the index is above a rising 30-week MA, then lump — P(underwater
at 12m) 2% vs 29% for lumping now, n=100, chart and table in the
attached doc" passes, with the doc actually attached.

### "Convince me" — one self-contained case (Den, Dec 18 2026)

Den: "when I ask you convince me you didn't do that in a good
way." The failure, Dec 17–18: the MSFT/TSM case was argued in
scattered chat lines off the Dec 16 prices ($422, "18x") while the
price had moved to $452; the call flipped buy → skip → buy inside
a day; and the TSM January gate moved only after he pushed. A case
he has to assemble himself from fragments across a day of chat has
failed even when each fragment was right.

Trigger: "convince me", "why buy", "why now", "you didn't
convince me", or any pushback on a standing recommendation. When
triggered, stop re-sending fragments and re-sending the ticket.
Deliver ONE case — one document or one message — with all five
parts, in this order:

1. **Price table, dated now.** Trigger price + date, recent low +
   date, current price, % off the trailing high, % above the low.
   Every number re-checked this session. Every multiple or
   valuation number in the case is recomputed at the current
   price, or labelled with the price it was computed at. A
   valuation claim carried over from an older price is banned:
   "18x" computed at $422 and repeated at $452 is a false claim,
   not a rounding.
2. **Why now — at most three reasons,** each labelled with its
   proof type: [book — title + author], [our test — exact cell,
   n, OOS period], [filing fact — dated], or [judgment]. A reason
   that cannot be labelled does not go in. Book and test stay in
   separate items (proof-gate rule 8).
3. **The strongest case against — at most three reasons, honest,**
   no strawman. It must name what waiting buys: the specific
   upcoming print, filing or check and its date. And what waiting
   costs: test numbers only when the exact variant — this delay,
   this setup — was tested; otherwise the word "untested".
4. **What changed since the plan was made.** Price move, new
   filings, audit or ledger verdict changes — listed, dated. If
   the recommendation itself changed, name the change and the new
   evidence that caused it. A flip with no new evidence is banned:
   pushback is not evidence, and the owner's skepticism is not
   evidence (the Dec 17 skip was exactly that, and was withdrawn).
5. **One decision, and the one thing that changes it.** A single
   ticket at the current price, and the single named event or
   number that reverses the call. No menu of options in place of
   the decision.

Standing rule attached to this protocol: **never repeat a ticket
without re-pricing it in the same session.** A ticket carries its
price and date; if the price moved, the share count and the total
are recomputed before the ticket is sent again. A stale ticket is
a stale claim.

### Pre-send checklist — run it on your own draft

For each suggestion in the draft: proof shown, not just cited —
plain-words claim, book (or "no book says this"), chart image,
table with probabilities / n / OOS period / benchmark / median-mean,
verdict, what's still unproven? Hash only as a footnote? If the
draft is a short chat recap, does it link or attach the proof
document, and does every line carry its headline probability?
Ledger row checked, and not FAIL? Exact parameters, not a neighbor?
Choice labelled as choice? If the owner asked "convince me" (or
pushed back on a standing call): the five-part case above, in one
place, with every price re-checked this session?

Then check every book claim in the draft the same way, because
that's the one that slipped through on Dec 17. Did you open the
reference file or source in this session and find this claim there,
or are you writing it from memory? Is every number attributed to
the author — threshold, percentage, growth band, holding period —
actually in the source, in those terms? Is a paraphrase from our
distillation presented as a paraphrase rather than a quotation? And
does any sentence blend book proof with backtest proof, so a tested
cell starts sounding like the author's rule or the author's rule
starts sounding tested? If a claim fails, it gets corrected to what
the source says, relabelled as our own inference or our own test, or
deleted — never softened with "roughly" and left standing.

If any answer is no: run the test, downgrade to watch-only with the
reason, or delete the suggestion. A draft that skips this checklist
is not ready to send.

**Sell / trim gate (Den, Dec 17 2026) — check this separately,
every time.** If the draft says sell, trim, exit, reduce, watch-sell,
"closest call", or carries an exit ticket, limit, or trim zone for a
holding — above all a holding at a loss — the seven-item research
file in the sell / trim gate under the decision map must exist, be
dated, and be linked or attached: (1) original thesis, (2) filed
evidence of the break, dated, (3) turnaround case, (4) valuation now
vs history and what's priced in, (5) book rule, (6) backtest or an
explicit "untested" label, (7) position size and tax. Any item
missing, stale, or answered from a headline means the gate fails.
The verdict then becomes **RESEARCH NEEDED**, with the missing items
named, and the sell language and every execution detail come out of
the draft. A guide headline, an earnings-miss headline, or a price
drop is a trigger to research, never the advice itself. The owner
thinking aloud is not a sell decision either, and it doesn't satisfy
any item on the list.

## Decision map — what is proven, with citations

| Problem | Proven rule | Proof |
|---|---|---|
| Monthly income | Invest into the index on arrival; no reserve, no valuation gate, no dip routing | Maggiulli, *Just Keep Buying* ch.14; continuous-income `313c4024` (80/20 ladder lost 135/135 5y cohorts); destination-timing `eb0600b` FAIL; valuation-gate `9a4a19d` FAIL |
| Lump index cash, return objective | Lump or split3; slow splits are insurance at a measured price | lump-vs-split `c4f10e2`, 184 starts (36m lump 1.450 vs split12 1.400) |
| Lump index cash, underwater objective | T-bills until index above a rising 30-week MA, then lump; median wait 5m, V-shape cost stated | Weinstein, *Secrets for Profiting in Bull and Bear Markets* (1988); underwater-deployment `5988348f`, H-084 PASS (P underwater 12m 2% vs 29%, n=100) |
| Single-name dip | First -20/-25% close is the trigger; credit widening = hybrid fast tranches, narrowing = price ladder | Suite 1 PASS OOS n=342-363; dip-regime-gates (widening +13.81% 63d n=146); drop-deployment `bea875b` |
| Missed / cheaper entry | Deep limits lose including unfilled; limits select for names that keep falling | starter-limits `8e310b2`, H-050 FAIL |
| Sell a holding | **No sell / trim without the seven-item research file below; otherwise RESEARCH NEEDED.** A researched exit needs a filed story break (guide cut, customer loss, financing failure) tested against the original thesis — judgment-labelled, proxy untested H-045; a guide or earnings-miss headline, price, quality rank and options color are triggers to research, not sell signals | Lynch, *One Up On Wall Street* (story test, sell criteria per category); quality-in-dip `70d032d` FAIL |
| Drift / rebalancing | Redirect contributions; drift control only, no return claim | Bernstein, *The Four Pillars of Investing*; rebalance-by-contributions `b1c572d` |
| Regime context, theme leads, thesis challenge | Trader Joe lens is UNTESTED colour: liquidity tells, bottleneck/margin mapping, driver falsification — questions and watchlists only, never timing, sizing or sells | `analyst-trader-joe`, H-094…H-103 UNTESTED; DXY gate H-015 FAIL; credit widening H-004 is the tested gate |
| Book rules (Graham, Faber, Antonacci, value averaging) | None beat immediate DCA on wealth post-publication; drawdown control real, labelled insurance | book-proposals `5d42ea97`, H-034 |

### Sell / trim gate — research first, verdict second (Den, Dec 17 2026)

Den: "not throw aways advices like adbe sell in loss without deep
research if story is broken." Two misses in one month are the reason
this gate exists, and neither was a close call that research happened
to lose. On ADBE, a weak guide headline was treated as a settled
story break and sell-at-a-loss advice followed, before anyone had
retested the original thesis against the filings, worked the
turnaround case, or asked what the lower price already discounts. On
CVNA, the owner thinking aloud about shrinking the portfolio got
recorded as an exit decision, and an exit ticket followed from it;
his Dec 17 correction was that earnings-growth potential remained and
the story did not look broken to him. A headline isn't a story test,
and thinking aloud isn't a decision.

**The rule is mechanical.** No sell or trim advice — especially
selling at a loss — goes out without deep research on file: a dated
document, linked or attached to the advice, covering all seven items.

1. **Original thesis.** Why the position exists, its Lynch category
   at purchase, and what had to stay true. Reconstruct it from the
   records; if it was never written down, say so and rebuild it from
   the filings at purchase rather than inventing one that fits today.
2. **Filed evidence of the break, dated.** The specific metrics that
   break item 1, from filings and company releases (10-Q/K, 8-K,
   earnings release and call), each with its date and its level
   before and after. A consensus miss or a guide below the Street is
   a lead, not evidence; the evidence is what changed in the business
   and whether it crosses the thesis's own kill criteria.
3. **Turnaround case.** The strongest honest case for holding, worked
   before the verdict: Lynch category now (a broken growth story may
   be a turnaround or a cyclical, each with different sell criteria),
   management's record and incentives, restructuring actually under
   way, and the balance sheet — cash flow, liquidity, debt maturities,
   whether the company can fund itself to the other side.
4. **Valuation now vs history, and what's priced in.** Current
   multiples against the company's own history and peers, and what
   growth or margin path today's price already discounts. A story can
   be genuinely worse and the stock still cheap for the worse story;
   selling a loss only makes sense against the price on offer.
5. **Book rule.** Title, author, and what the book actually says for
   this category — Lynch, *One Up On Wall Street*, gives sell criteria
   per category, so cite the criterion that applies and whether the
   filing evidence meets it. Check it against the reference file
   first and keep it separate from item 6's backtest (proof-gate
   rules 7 and 8). If no book covers the case, write that.
6. **Backtest, or an explicit "untested" label.** The story-break
   proxy is untested (H-045), so the sell itself usually carries that
   label and stays judgment. Execution tests don't fill this item:
   sell-rules `24cbcc33` says a decided exit sells now rather than on
   a ladder, which governs *how* to execute and proves nothing about
   *whether* to sell this name.
7. **Position size and tax.** Size against the portfolio and the risk
   of being wrong, holding period, gain or loss character, what the
   loss offsets, and any wash-sale constraint if re-entry is part of
   the plan. The loss itself is neither a reason to sell nor a reason
   to hold, and tax harvesting is its own decision with its own proof.

**Triggers are not advice.** A guide headline, an earnings-miss
headline, or a price drop — however sharp — opens the research file.
It never supplies the verdict, and it never shortens the list. Until
all seven items are on file, the verdict is **RESEARCH NEEDED**, with
the missing items named and an owner working them. It is not sell,
not watch-sell, not "closest call", and it carries no exit ticket,
limit, trim zone, or redeployment plan, because soft versions of a
sell do the same damage as the sell: they anchor the decision before
the research that was supposed to make it. The owner's thinking aloud
about exits, concentration, or shrinking the portfolio doesn't change
this — record it as a question to research, never as his decision,
and never as a substitute for any item above.

## Routing — the specialists

Load the specialist for the question; this skill's proof gate still
governs whatever advice comes out.

- Stock questions, one entry point → `analyst-stocks`
  (dzianisv/NonFinancialAdviceAgents, `.agents/skills/analyst-stocks/`):
  Cases A–E (underwater / broken-story audit, new entry, market
  regime, trim / sizing, tax and sync) route to the specialists below
  and hand every buy / sell back to this gate.
- Business quality, story test, category, sell criteria →
  [`analyst-peter-lynch`](../analyst-peter-lynch/SKILL.md) — the one
  canonical Lynch skill (the former `investor-peter-lynch` lens and its
  `scripts/lynch_metrics.py` are merged into it). Its PEG / fair-value
  numbers print N/A for cyclicals, turnarounds and depressed or
  declining EPS; never quote a PEG fair price for those categories.
- Stage, knife or dip, trend confirmation →
  [`analyst-weinstein`](../analyst-weinstein/SKILL.md)
- Options positioning (descriptive only, H-023/H-024) →
  [`whale-options-flow`](../whale-options-flow/SKILL.md).
  There is no `analyst-options` skill; this is where options live,
  plus the options leg of stocks-report.
- Daily report, one-pager card, smart-money watchlist →
  [`stocks-report`](../stocks-report/SKILL.md)
- Dip alerts, tranche tickets, buy plans →
  [`stocks-dip-alert`](../stocks-dip-alert/SKILL.md) +
  [`credit-regime-dip-deployment`](../credit-regime-dip-deployment/SKILL.md)
- Deep dive, timing and hedging layer →
  [`analyst-hedgefund`](../analyst-hedgefund/SKILL.md)
- Insider / congress / 13F signal weights →
  [`smart-money-signals`](../smart-money-signals/SKILL.md)
  (signals, never vetoes — the analyst weighs them)
- Crypto / DeFi / on-chain questions →
  [`analyst-crypto`](https://github.com/dzianisv/NonFinancialAdviceAgents/tree/main/.agents/skills/analyst-crypto)
  (crypto-native hub/router and decision checklists; dzianisv/NonFinancialAdviceAgents `.agents/skills/analyst-crypto/`, which routes to `crypto-portfolio-sentry`, `crypto-defi-portfolio-manager` and `crypto-alert-uptrend` in the same repo; shared data core `crypto-defi-yield-data`)
- Testing any claim → `backtest` skill in the backtest repo
  (`.agents/skills/backtest/`, dzianisv/NonFinancialAdviceAgents),
  ledger `backtests/hypotheses.md`, suites `backtests/<name>/`.
- AI-stack lens → `local-matveev-ai-investing` (internal skills;
  UNTESTED H-053, watch-only).
- Macro regime context, new-theme mapping, challenging a thesis,
  generating leads → `analyst-trader-joe` (backtest repo
  `skills/analyst-trader-joe/`, symlinked into custom-skills;
  UNTESTED H-094…H-103). Full use cases and bans below.
- Portfolio data refresh → `stocks-portfolio` / `crypto-portfolio-sentry`
  (position lister mode; backtest repo `.agents/skills/`, dzianisv/NonFinancialAdviceAgents; read-only data, no advice).

### When to use analyst-trader-joe — and when not to

Trader Joe (@hitraderjoe, full archive distilled Dec 17 2026) is a
retail macro-narrative lens, not a trader: liquidity regime tells
(dollar, Bitcoin, M2, real rates, regional banks), theme mapping to
the supply-chain bottleneck and where the margin sits, and driver
falsification — name what else must be true if the headline driver is
right, then check the cross-section. Everything in it is UNTESTED
(H-094…H-103), he publishes no track record, and its most mechanical
component already failed alone (DXY gate, H-015).

**Use it for:**

1. **Regime context before a big allocation.** Before lump cash,
   a large tranche, or a portfolio-level change, run his liquidity
   tells beside our tested credit gate. The output is dated facts
   and "orderly or panic?", not a deploy/don't-deploy call.
2. **Mapping a new theme.** When a theme is real but the obvious
   winner is crowded, map the chain to the constraint, ask where
   the margin sits and whether it's moving, and name who breaks
   first. Matveev does the filing-level backlog work; Joe adds the
   macro overlay and margin-location question.
3. **Challenging a thesis we already hold.** Driver falsification
   is his best habit and the main reason the skill exists. Run it
   on our own dip buys and holds: if our story is right, what else
   must be true in backlog, deal terms, or the cross-section?
   Flags it surfaces become dated checks (e.g. a flat backlog
   becomes the print to read before tranche 2), not verdicts.
4. **Generating leads.** Watchlist names, bottlenecks nobody is
   covering, social crowdedness as a question. Leads then go
   through Lynch for quality and the ledger for timing, like any
   other lead.

**Never use it for:**

- **Entry timing.** He has no triggers, stops or levels, and his
  liquidity intuition points the wrong way on our best test:
  credit widening is when the fresh −20% dip paid (H-004), while
  his warning setup would watchlist exactly that entry. Dec 17
  2026 is the worked example — his regime read said watchlist
  everything, the tested gate said the MSFT tranche stands, and
  the tested gate governs. State the disagreement; don't average it.
- **Sizing.** One sized position in 173 posts, premium vs notional
  unstated. Sizing stays the owner's choice under the proof gate.
- **Sell decisions.** His exits are macro feel and option expiry.
  Sells go through the seven-item research file above; a Joe
  regime read can open that file, never fill it.
- **Advice on its own.** No track record, selective retrospectives,
  funnel-shaped content. Any testable claim gets its H-094…H-103
  row cited as UNTESTED, and a name it likes is watch-only until
  Lynch plus a tested trigger say otherwise.

The skill points back here as its governing entry point, and its
checklist ends by handing the result to this proof gate.

Legacy panels (`stocks-advisor`, `stocks-advisor-fast` in the
backtest repo) predate the proof gate. Their analysis can be input;
their advice may not be delivered without passing this skill.

## How advice is delivered

Short, plain, technical — but short never means hash-only (see
Presentation above: chart, table and probabilities shown per action,
or a chat recap that attaches the proof document and keeps the
headline probability on every line). Verdict first, proof shown
inline, what would change the call, and the exact trigger to watch.
Separate sourced fact / backtest result / book claim / analyst judgment / owner's
choice — never blur them into one confident sentence.

## Don't reinvent the wheel (Den, Dec 17 2026)

Before any new rule, test, or skill section, check in this order:

1. `backtests/hypotheses.md` — if we already tested it, cite the
   suite. December 2026 re-derived monthly DCA beating dip-waiting
   before noticing it is Maggiulli's whole book.
2. The literature: `book-proposals` suite (`5d42ea97`) plus the
   Dec 17 review — Maggiulli *Just Keep Buying*, Graham *The
   Intelligent Investor*, Bernstein *The Four Pillars of Investing*,
   Asness et al. "Sin a Little" (2017), Shiller *Irrational
   Exuberance*, Faber GTAA. If a book settled it, cite the book;
   replicate only when the author's exact rule needs a local answer.
3. The specialist skills above — the method may already live there.

A new backtest is only for genuinely open questions: credit-gated
single names, the underwater objective for lump cash, missed entry,
and whatever the ledger queues next. This skill follows its own rule:
router, proof gate and decision map only — every method stays in its
specialist, nothing here duplicates one.
