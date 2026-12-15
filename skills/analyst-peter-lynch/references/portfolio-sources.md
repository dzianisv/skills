# Portfolio — data sources for the daily review

Read holdings at run time from the portfolio source configured in the private (non-repo) copy of this file. The spreadsheet ID stays there. Never write it, position sizes, or cost basis into this repo.

The tabs below are an example layout (one sheet, one tab per brokerage account). A private copy may use different tab names and ranges.

## Tabs that matter for the stock review

| Tab | Contents | How to read |
|-----|----------|-------------|
| `Robinhood` | Main equity positions: Symbol, Quantity, Type, Cost Basis, Price, USD, PnL, Fair Market Value. Individual stocks + index/sector ETFs. | `hatch_gws_cli sheets spreadsheets values get --params '{"spreadsheetId":"<id>","range":"Robinhood!A1:H50"}'` |
| `Fidelity` | Example: row 2 is the taxable brokerage account as ONE static total line (Type Bonds, mostly T-bills; its note carries the as-of date and the cash/T-bill/stock split). Below it, the Traditional IRA, Roth IRA and HSA are listed by position with live prices, and Cash Management is a single Cash row. Equity tickers for the stock review come from the IRA/HSA rows only; brokerage-account stock positions are not itemized. | `Fidelity!A1:H20` |
| `Chase` | Example: brokerage positions. | `Chase!A1:H20` |
| `Brokerages` | Example: an employer stock plan plus a small second brokerage. Ignore fractional positions that are not part of the review. | `Brokerages!A1:H30` |
| `Plan` | Recurring auto-invest schedule. Context for what the "auto-pilot" is buying. | — |
| `Crypto`, `DeFi` | Token positions — out of scope for the stock skill. | — |
| `Totals` | Example: portfolio-wide allocation. Category lines (Bonds, Stock, Crypto, Stable Coins, Cash, Commodity, Private Equity) are formulas over the source tabs by Type; Total (C11) sums the source tabs' USD columns. The category sum must equal Total. Context only for the stock review. | `Totals!A1:E12` |
| `All positions`, `Exits` | Example: DeFi position ledger and closed-position log. In this layout, Crypto (C6) and Stable Coins (C7) on Totals read from them live. | — |

## Reading pattern

In this example, read `Robinhood` first, then `Chase` and `Brokerages` for names that also appear there, then `Fidelity` for the itemized retirement-account rows. All reads are cheap; values refresh on the user's own update cadence. Prices in the sheet may lag — always cross-check today's price via `browser.search` (finance vertical) before any verdict.

## Sheet maintenance rules

- **No static market prices.** Every market price is a live formula: `GOOGLEFINANCE` for stocks, ETFs and BTC/ETH (`=GOOGLEFINANCE("BATS:SPYI")`, `=GOOGLEFINANCE("CURRENCY:BTCUSD")`), and the sheet's live crypto price function or a public price API for other coins. Cost basis and entry prices stay static, because they are facts. Stablecoins and cash stay at 1. The only accepted static value in this example is the Fidelity brokerage total line, plus manual-value rows with no market price (T-bill quotes per $100, I-Bonds, cash).
- **Reconcile after every edit.** Check that the Totals category sum equals Total (C11 in this example). Explain any gap, for example an unsettled "Pending activity" row that only Total sees. Never leave a summary or "TOTAL" row inside a source tab's USD column, because Total sums whole columns and would count it twice.
- **Unit traps.** T-bill prices are quoted per $100, so value = qty × price / 100. Check tickers resolve to the right listing (SPYI on BATS, not a mispriced default).
- **Back up before editing.** Duplicate a tab as `<Tab> backup YYYY-MM-DD` before changing it, and never overwrite an existing backup. Backup tabs with live formulas still point at live cells, so don't repoint shared cells they read.
- **Don't delete rows you can't attribute.** If a tab is missing rows, compare against saved exports and report it instead of guessing.
