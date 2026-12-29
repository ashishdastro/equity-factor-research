# Data audit: is there a defensible free dataset?

Date: 2026-12-29. Coverage only; no signal or strategy return was computed.

## Finding

Yahoo Finance is rejected as the main price source. It lacks 20.5% of S&P 500 member-days in 2016, 38.5% in 2008 and
62.7% in 1996, and the gaps are the companies that left the market. Of 102 index spells that ended in an
acquisition since 2016, Yahoo covers 2.

| Year | Member-days with a price for the right company |
|---|---|
| 1996 | 37.3% |
| 2000 | 46.2% |
| 2008 | 61.5% |
| 2012 | 69.6% |
| 2016 | 79.5% |
| 2020 | 89.6% |
| 2023 | 94.2% |
| 2026 | 98.3% |

Full table: run `python scripts/audit_yahoo.py`.

## Two separate errors

1. **Missing companies.** Lehman Brothers, SVB, Signature Bank, First Republic and the pre-2009 General Motors have no usable
   history. Five companies acquired between August and December 2026 already have only one priced day each.
2. **Reused symbols.** 42 spells return prices for a different or unverified company. Asking for `WM` in 2007, when it was
   Washington Mutual, returns Waste Management. Counting any price as coverage would hide this. Each doubtful case
   is listed in `data/reference/yahoo_identity_review.csv`; unresolved cases are treated as unusable.

## Universe

S&P 500 membership from [fja05680/sp500](https://github.com/fja05680/sp500) (MIT), commit `6dbde3d1`. It is an individual's
reconstruction, not an official S&P record. Its author says 689 changes before 2013 have dates that no announcement confirms.
Our tests confirm that its two files agree on every change date and check known events (Lehman, Tesla, SVB, Facebook/Meta).

Checked against Wikipedia on 2026-12-29 (`scripts/check_membership_wikipedia.py`): today's 503 members match exactly. Since
2016, 217 of 233 additions and 218 of 234 removals match to the day, and 6 of each differ by a week or less. The other 10 of
each mostly come from ticker changes and mergers, which the two sources record differently. This is a consistency check, not
independent proof, because the source itself starts from Wikipedia for changes since 2019.

Three tickers pass from one company to another inside a single interval and must be split before prices are joined: `FOX` and
`FOXA` (Twenty-First Century Fox, then Fox Corporation, March 2019) and `IR` (Ingersoll-Rand, then the former Gardner Denver,
March 2020).

## Proposed source

Alpaca's free plan: daily US data [since 2016](https://docs.alpaca.markets/us/docs/about-market-data-api). An independent
project, [sp500-survivorship-free-data](https://github.com/Ade-omole/sp500-survivorship-free-data), reports at least 95% of
trading days for nearly every spell since 2016, delisted companies included. That is its author's claim. We must reproduce
it with this audit before any factor work.

CRSP through WRDS remains better: longer history and recorded delisting returns.

## Acceptance test for any price source

- At least 98% of member-days priced in every year of the study.
- Every company that left by acquisition or bankruptcy is priced to its last trading day, or listed by name as missing.
- No symbol resolves to a different company.
- Each exit has a stated final return: deal value or last close for acquisitions, a documented loss for failures.

## Known limits

- The S&P 500 is large companies chosen by a committee. Results will not describe small stocks.
- Data from 2016 covers few market regimes and no 2008-style crisis.
- Free data has no point-in-time sector history.
