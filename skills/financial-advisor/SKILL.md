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
   bears on this action (chapter/section when known). If no book
   says this, write "no book says this" — that's a valid answer and
   it's better than dressing our own inference up as someone else's
   rule.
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

### Pre-send checklist — run it on your own draft

For each suggestion in the draft: proof shown, not just cited —
plain-words claim, book (or "no book says this"), chart image,
table with probabilities / n / OOS period / benchmark / median-mean,
verdict, what's still unproven? Hash only as a footnote? If the
draft is a short chat recap, does it link or attach the proof
document, and does every line carry its headline probability?
Ledger row checked, and not FAIL? Exact parameters, not a neighbor?
Choice labelled as choice? If any answer is no: run the test,
downgrade to watch-only with the reason, or delete the suggestion.
A draft that skips this checklist is not ready to send.

## Decision map — what is proven, with citations

| Problem | Proven rule | Proof |
|---|---|---|
| Monthly income | Invest into the index on arrival; no reserve, no valuation gate, no dip routing | Maggiulli, *Just Keep Buying* ch.14; continuous-income `313c4024` (80/20 ladder lost 135/135 5y cohorts); destination-timing `eb0600b` FAIL; valuation-gate `9a4a19d` FAIL |
| Lump index cash, return objective | Lump or split3; slow splits are insurance at a measured price | lump-vs-split `c4f10e2`, 184 starts (36m lump 1.450 vs split12 1.400) |
| Lump index cash, underwater objective | T-bills until index above a rising 30-week MA, then lump; median wait 5m, V-shape cost stated | Weinstein, *Secrets for Profiting in Bull and Bear Markets* (1988); underwater-deployment `5988348f`, H-084 PASS (P underwater 12m 2% vs 29%, n=100) |
| Single-name dip | First -20/-25% close is the trigger; credit widening = hybrid fast tranches, narrowing = price ladder | Suite 1 PASS OOS n=342-363; dip-regime-gates (widening +13.81% 63d n=146); drop-deployment `bea875b` |
| Missed / cheaper entry | Deep limits lose including unfilled; limits select for names that keep falling | starter-limits `8e310b2`, H-050 FAIL |
| Sell a holding | Filed story break (guide cut, customer loss, financing failure) — judgment-labelled, proxy untested H-045; price, quality rank and options color are not sell signals | Lynch, *One Up On Wall Street* (story test, sell criteria per category); quality-in-dip `70d032d` FAIL |
| Drift / rebalancing | Redirect contributions; drift control only, no return claim | Bernstein, *The Four Pillars of Investing*; rebalance-by-contributions `b1c572d` |
| Book rules (Graham, Faber, Antonacci, value averaging) | None beat immediate DCA on wealth post-publication; drawdown control real, labelled insurance | book-proposals `5d42ea97`, H-034 |

## Routing — the specialists

Load the specialist for the question; this skill's proof gate still
governs whatever advice comes out.

- Business quality, story test, category, sell criteria →
  [`analyst-peter-lynch`](../analyst-peter-lynch/SKILL.md)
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
- Crypto token fundamentals →
  [`analyst-crypto`](../analyst-crypto/SKILL.md)
- Testing any claim → `backtest` skill in the backtest repo
  (`.agents/skills/backtest/`, dzianisv/NonFinancialAdviceAgents),
  ledger `backtests/hypotheses.md`, suites `backtests/<name>/`.
- AI-stack lens → `local-matveev-ai-investing` (internal skills;
  UNTESTED H-053, watch-only). Portfolio data refresh →
  `stocks-portfolio` / `crypto-portfolio` (backtest repo
  `.agents/skills/`; read-only data, no advice).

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
