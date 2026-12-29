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
