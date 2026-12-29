# Decisions fixed before any signal was computed

Date: 2026-12-29. Changes after this date must be added below with a reason, never edited in place.

- **Development:** returns through 2023-12-31. With data from 2016 and a 12-month lookback, the first signals are in early 2017.
- **Holdout:** 2024-01-01 onward. Sealed in `src/efr/holdout.py`; each opening is logged to `docs/holdout_access.log`.
- **If CRSP becomes available:** development extends backwards. The holdout does not move.
- **Primary signals:** 12-1 month momentum; 12-month realized volatility (low is good); prior-month return (low is good).
- **Primary test:** monthly rank information coefficient against the next month's return.
- **Everything else** (other lookbacks, weightings, weekly reversal, combinations) is secondary and enters the multiple-testing count.

## What this sample can and cannot show

Seven development years is short. A strategy's t-statistic is about its annual Sharpe ratio times the square root of the
years, so reaching t = 2 needs a Sharpe of about 0.76, before any multiple-testing correction. A weak result may
therefore mean too little data, not no effect.

The holdout is untouched by this project, but these factors are widely studied and their recent performance is public.
It guards against our own tuning, not against that prior knowledge.

## Additions before any signal was computed (2026-12-29)

- **Universe and prices:** S&P 500 members on the day, Alpaca prices from 2016, corrected as described in `data_audit.md`.
- **Exits:** a failure returns -100% after its last close. Every other exit returns 0% after its last close, and the money waits in
  cash until the next rebalance. Results will also be shown with failures at -50%, because -100% flatters short positions.
- **Signals use the return column `ret`**, never the vendor's adjusted close.

## Factor tests, fixed before any factor was computed (2026-12-29)

**Timing.** Signals use data up to the close of the last trading day of a month. The first signal date is 2017-01-31, the last is
2023-11-30, so every forward return ends inside development (83 months).

**Universe.** Index members on the signal date with at least 200 daily returns in the past 252 trading days and a month-end price
history covering the signal's lookback. Excluded stocks are counted and reported.

**Signals.** Higher always means a higher expected return.

| Signal | Definition |
|---|---|
| Momentum | Total return from the end of month t-12 to the end of month t-1 |
| Low volatility | Minus the standard deviation of the last 252 daily returns |
| Reversal | Minus the total return during month t |

Each is turned into a cross-sectional rank, then a z-score of the rank, so outliers cannot dominate.

**Primary tests: three, one per signal.** Mean monthly Spearman rank correlation (IC) between the signal and the next month's
total return. Two-sided t-test with Newey-West errors, 3 lags. Holm correction across the three; significant means adjusted p < 0.05.

**Secondary tests, reported as a separate family with Benjamini-Hochberg correction:**

1. Top-minus-bottom decile return, equal weighted, for each signal (3 tests).
2. Mean IC against the beta-adjusted next-month return, for each signal (3). Beta is from the last 252 days against SPY. This matters
   for low volatility, whose claim is about risk-adjusted returns.
3. Mean IC when trading starts one day after the signal, for each signal (3). This guards against bid-ask bounce and closing-price errors.
4. The average of the three z-scores: IC and decile spread (2).

**Descriptive only, no significance claims:** IC at horizons of 1, 2, 3, 6 and 12 months, IC by year, decile averages, correlations
between signals, and month-to-month change in the top decile.

**No parameter will be changed after seeing these results.** Alternative lookbacks belong to the robustness stage and add to the count.

## Portfolio backtests, fixed before any portfolio was run (2026-12-29)

The factor tests had already been seen when this was written: no signal was significant. Nothing below was chosen to change that.

**Portfolios.** For momentum, low volatility, reversal and the equal average of the three z-scores:

- *Long-only:* the top decile, fully invested.
- *Long-short:* 100% long the top decile, 100% short the bottom decile. Interest on cash is not counted, so its return is comparable to
  an excess return.
- *Weights:* equal, or proportional to 1 / trailing 252-day volatility.

*Weekly extension:* reversal on the past five trading days, rebalanced weekly, equal weighted.

**Timing.** The signal uses the month-end close. Trades happen at the next trading day's close, and returns start after that. Weights
drift between rebalances. The backtest ends on the last trading day of 2023.

**Costs (base case).** 10 basis points of value traded, each way, for spread, commission and slippage. Shorts pay 0.50% a year to
borrow. These are assumptions, not measurements. Results are also shown at 0, 5 and 20 basis points, with the break-even cost.

**Exits.** As fixed earlier: failures lose 100% after the last close, with a -50% version shown.

**Primary tests: 8, equal weighted, net of base costs, Holm correction.** Four signals times:

- long-only: mean monthly return minus the equal-weighted return of all index members;
- long-short: mean monthly return.

The equal-weighted universe is held to the same timing and costs. SPY is reported next to it because it is what an investor could buy,
but it is weighted by company size, so beating or trailing it mixes signal and size effects.

**Secondary family (Benjamini-Hochberg):** the 8 volatility-weighted versions and the 2 weekly versions.

**Descriptive:** Sharpe ratio, volatility, drawdown, turnover, market beta, regression on Ken French's market, size, value, momentum and
short-term reversal factors, and sector weights. Sectors are today's labels for companies still in the index, because free
point-in-time sectors were not available; the share of weight covered is reported.

## Robustness, fixed before any of it was run (2026-12-29)

The main factor and portfolio results had been seen: nothing was significant. These checks ask whether that conclusion depends on
regime, lookback or design. They are not a search for a winner, and none of them changes what the holdout will test.

**A. Regimes (8 tests).** Each month is classified on the signal date with past data only:

- *Volatility:* SPY's 63-day volatility above or below its median over all earlier days.
- *Trend:* SPY's total-return index above or below its 200-day average.

For the three signals and the combination: difference in mean IC between the two states. IC by episode (2017-2019, 2020, 2021, 2022,
2023) is descriptive.

**B. Lookbacks (8 tests).** Mean IC of momentum over 3, 6 and 9 months skipping the latest, and 12 months without skipping; volatility over 63
and 126 days; reversal over 5 and 10 trading days.

**C. Portfolio designs (12 tests).** For the three signals and the combination, after base costs:

- long-short quintiles instead of deciles;
- long-short deciles with each side scaled to a market beta of one, using trailing 252-day betas, scaling limited to between 0.5 and 2;
- long-only with a buffer: a stock enters in the top 10% and stays until it leaves the top 30%, measured against the universe.

**D. Walk-forward (3 tests).** From the 25th month on, each month uses only ICs or returns already realized:

- *Pick the winner:* the variant with the highest average past IC, among the 3 base signals and 8 alternatives.
- *IC-weighted combination:* the three z-scores weighted by past average IC, negatives set to zero; equal weights if all are negative.
- *Ridge regression:* next-month return rank on the three z-scores, penalty chosen by 5-fold cross-validation in time order on past data.

Each is scored by mean IC in the following month. The equal-weighted combination over the same months is shown for comparison.

**Corrections.** Benjamini-Hochberg across all 31 tests. In addition, a reality check asks whether the best variant is better than the best
of as many useless ones: the largest t-statistic across the 12 IC variants (3 base, 8 alternatives, 1 combination) against 5,000 stationary
bootstrap samples with an average block of 3 months, one-sided.

**Holdout test, fixed now.** One run, 2024-01-01 to 2026-12-24, on the original specification only: mean IC for the three signals (Holm) as
primary; the combination and the 8 equal-weighted portfolios as secondary. It will be opened once, whatever the results here.

## Holdout run details, written before opening it (2026-12-29)

- The project owner approved opening the holdout once.
- Signals from 2023-12-29 to 2026-11-30 give 36 forward months. The last one is partial and ends with the data, on 2026-12-24.
- Portfolios trade from 2024-01-02 with the same rules, costs and exit treatment as in development.
- Primary: mean IC of momentum, low volatility and reversal, Newey-West errors with 3 lags, Holm correction across three.
- Secondary, Benjamini-Hochberg across nine: IC of the combination, and the 8 equal-weighted portfolios after costs.
- The script was rehearsed on 2022-2023 development data first and had to reproduce the known monthly ICs.
- The result is reported whatever it is. No second run with different settings will be reported as a holdout result.

## Data correction after publication, written before any rerun (2026-12-29)

A comparison with an independent dataset ([sp500-data](https://github.com/Johnbrick123/sp500-data)) found errors in our returns: three missed
spin-offs (Yum China, Citrix GoTo, Starwood Vistana), several wrong or doubled dividends, and closes that were off for single days,
mostly in March 2020. The fix is a rule, not a list of favourable changes:

- 13 more events are entered in `return_events.csv` and 19 closes in `close_fixes.csv`.
- Where Yahoo has the same company and its daily return differs from ours by more than 0.5 percentage points, Yahoo's is used. Five exceptions where Yahoo itself is wrong are in
  `second_source_exceptions.csv`.

Every test is then rerun with no change to its definition, on development and holdout, and the new numbers replace the old ones whatever
they show. The size of each change is reported.

## Longer history, fixed before any of it was computed (2026-12-29)

The project owner asked for a longer history. Everything above had been seen: nothing was significant. Two sources are used. Neither can
be called unseen in the way the holdout was, because these effects were discovered on data from these years. That is a known bias
in favour of the signals, and the results must be read with it in mind.

**What is not used.** The suggested [sp500-data](https://github.com/Johnbrick123/sp500-data) starts in 1970, but its prices before 1996 and
many departed companies until about 2010 are copied from CRSP, a licensed database. CRSP's
[terms](https://www.crsp.org/policies-statements/) ask non-subscribers to get permission first. Those rows are removed before anything is computed.

**A. Published portfolios, 1963 to 2026.** Ken French publishes returns of portfolios sorted on these signals, built from CRSP and free to use.
We use the largest of his five size groups, value weighted, and take the top fifth minus the bottom fifth:

- momentum on returns from month t-12 to t-2; reversal on the previous month's return, losers minus winners; low volatility as low minus high variance
  over 60 days (our own signal uses 252 days).
- *Primary (3 tests, Holm):* mean monthly spread from July 1963 to January 2017, the months before our own sample begins.
- *Regimes (3 tests, Holm):* the pattern suggested by 2017 to 2023, on the same earlier months. Expected signs: momentum lower in volatile markets, reversal
  higher in volatile markets, reversal lower in rising markets. States are defined as before, from the French market return: 63-day
  volatility against its median over all earlier days, and level against the 200-day average, both at the end of the previous month.
- *Secondary (15 tests, Benjamini-Hochberg):* market-adjusted alpha of each spread (3); the equal average of the three (1); each spread after its
  main publication, from April 1993 for momentum, August 1990 for reversal and March 2006 for low volatility, to January 2017 (3); each spread after the
  yearly trading and borrowing cost of our own long-short portfolio (3); each spread from February 2017 to the end of the file (3); momentum
  and reversal from the start of the files to June 1963 (2).
- *Check:* correlation with our own decile spreads over the shared months.

**B. Individual stocks, 2010 to 2016.** sp500-data without its CRSP rows. The start year is set by a coverage rule: the first year from which at least 95% of
member-days are priced from other sources in every year. That gives signals from 2009-12-31 to 2016-12-30, 85 months, ending where our own sample
begins. Prices come from Yahoo, Tiingo and Quandl's WIKI file, as collected by that dataset.

- Signals, timing, costs and tests are exactly those of the holdout run: three mean ICs as primary (Holm), nine secondary tests (Benjamini-Hochberg).
- Days carried forward without a trade count as missing. A stock whose prices stop returns 0% after its last price.
- The missing stocks are companies that later left the index, so some survivorship bias remains. Its size is reported as the share of member-days missing.
- Mean IC over all 204 months from three sources is descriptive.
