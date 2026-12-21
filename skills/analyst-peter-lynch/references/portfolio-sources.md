# Portfolio — data sources for a holdings review

The holdings live wherever the operator keeps them (a spreadsheet, a brokerage export, a positions CSV). The location, account names, position sizes and cost basis are **private**: keep them only in the operator's workspace (non-repo) copy of this file and read them from there at run time. Never write a spreadsheet ID, account number, share count, cost basis or a personal ticker rule into this public repo.

## What to read

| Data | Why the Lynch pass needs it |
|------|-----------------------------|
| Ticker, quantity, cost basis | Size and tax character for the sell gate (financial-advisor item 7) — never a reason to sell by itself |
| Original thesis / category at purchase, if recorded | financial-advisor sell gate item 1; if never written down, say so and rebuild it from the filings at purchase |
| Account type (taxable vs tax-advantaged) | Loss harvesting and wash-sale constraints only |

## Rules

- Individual stocks only. ETFs, funds, bonds and crypto tokens are out of scope for this skill.
- Prices in a spreadsheet may lag — re-fetch the price live (`scripts/lynch_metrics.py` prints it with its date) before any verdict.
- Any standing personal rule (e.g. "never trim X") belongs to the operator's private copy, is labelled as the operator's rule, and is never presented as a Lynch rule.
