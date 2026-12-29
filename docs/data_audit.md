# Data audit: is there a defensible free dataset?

Date: 2026-12-29. Coverage only; no signal or strategy return was computed.

## Verdict

**Pass, for S&P 500 members from 2016 on, with the limits listed at the end.** Prices come from Alpaca, joined to
point-in-time membership, with the vendor's returns corrected on corporate-event days. Yahoo fails and is used only as a check.

## Alpaca results (data to 2026-12-24)

| Check | Result |
|---|---|
| Member-days priced | at least 99.98% in every year, 2016 to 2026 |
| Longest gaps | a few final days before some takeovers, listed by the audit script |
| Right company | closes equal what traded under the ticker that day, except 9 days in January 2016 for `CB` (ACE took over the symbol) and one for `IR` |
| Duplicate or impossible bars | no impossible bars; single-day closing errors were found later and corrected, see below |
| Index members whose prices stop | 103: 3 failures (SVB, Signature, First Republic) and 100 acquisitions, conversions or symbol cut-offs |
| Cash deals in development with vendor terms | 8 of 8 last closes within 1% of the deal price |

### The vendor's adjusted prices were wrong on event days

Taken as given, Alpaca's adjusted series shows TEGNA losing 78% on the day it spun off Cars.com, and DuPont gaining 149% on the
day it spun off Corteva. Some spin-offs were counted twice and many were ignored. We recomputed returns for listed
spin-offs, share conversions and split ticker histories from raw prices:

`(shares held * close + value of shares or cash received) / previous close - 1`

In the development period, 46 of 69 repriced events moved by more than 2 percentage points. Events are in
`data/reference/return_events.csv`, and spin-offs in Alpaca's own list are added automatically. The same rule was applied to the
holdout, where 7 events changed; those returns were not looked at.

### Errors found later by an independent dataset

On 2026-12-29 the panel was compared with [sp500-data](https://github.com/Johnbrick123/sp500-data) on 1.39 million shared member-days. 331 returns differed by
more than 2 percentage points, and the errors were mostly ours:

- **Three missed spin-offs:** Yum China (YUM shown at -29.7%, correct +0.7%), Citrix GoTo (-21.9%, correct -1.8%) and Starwood Vistana (-8.4%, correct -0.7%).
- **Wrong dividends:** some missed, some counted twice, one booked that was not paid.
- **Closes off for one day**, about 290 of them large, nearly all from 9 to 19 March 2020. For Carnival on 12 March, Alpaca gives -15% and two other vendors -31%.

The [correction](preregistration.md) was fixed before any rerun: 13 reviewed events, 19 reviewed closes, and Yahoo's return wherever it covers the same company and differs by more than
0.5 points. Seven returns still differ by more than 2 points from the independent dataset. In most of them that dataset uses a different company's history
(Tyco for Johnson Controls, Smurfit for WestRock).

**Effect on results: none of substance.** No development IC average moved by as much as 0.001, and no test changed its verdict.

## Yahoo results

Yahoo Finance is rejected as the main price source. It lacks 20.7% of S&P 500 member-days in 2016, 38.5% in 2008 and
62.7% in 1996, and the gaps are the companies that left the market. Of 102 index spells that ended in an
acquisition since 2016, Yahoo covers 2.

| Year | Member-days with a price for the right company |
|---|---|
| 1996 | 37.3% |
| 2000 | 46.2% |
| 2008 | 61.5% |
| 2012 | 69.6% |
| 2016 | 79.3% |
| 2020 | 89.4% |
| 2023 | 94.0% |
| 2026 | 98.3% |

Full table: run `python scripts/audit_yahoo.py`.

## Two separate errors

1. **Missing companies.** Lehman Brothers, SVB, Signature Bank, First Republic and the pre-2009 General Motors have no usable
   history. Five companies acquired between August and December 2026 already have only one priced day each.
2. **Reused symbols.** 43 spells return prices for a different or unverified company. Asking for `WM` in 2007, when it was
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

## Source

Alpaca's free plan: daily US data [since 2016](https://docs.alpaca.markets/us/docs/about-market-data-api). The method of asking for
each ticker "as of" a past date follows [sp500-survivorship-free-data](https://github.com/Ade-omole/sp500-survivorship-free-data);
the code and the event corrections here are our own. CRSP would still be better: longer history and recorded delisting returns.

## Acceptance test for any price source

- At least 98% of member-days priced in every year of the study.
- Every company that left by acquisition or bankruptcy is priced to its last trading day, or listed by name as missing.
- No symbol resolves to a different company.
- Each exit has a stated final return: deal value or last close for acquisitions, a documented loss for failures.

## Known limits

- Spin-off ratios before 2020 were entered by hand and checked by whether the resulting return is plausible and, where possible,
  against Yahoo. They have not been checked against company filings.
- Departed companies now have a second price source for returns that differ by more than 2 points, but smaller errors could remain.
- Four spin-offs or warrant issues have no first-day price for the new security, so the vendor's return is kept.
- `UA` and `UAA` stop at their 2022 index exit; positions are closed at that day's price.
- The S&P 500 is large companies chosen by a committee. Results will not describe small stocks.
- Data from 2016 covers few market regimes and no 2008-style crisis.
- Free data has no point-in-time sector history.
