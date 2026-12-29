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
