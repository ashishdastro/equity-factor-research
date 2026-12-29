# Do the three signals predict returns?

Development period only: 83 monthly signals, 2017-01-31 to 2023-11-30. The definitions and tests were
[committed](preregistration.md) before any factor was computed, and the tests have not changed since. Numbers include the
[data corrections](data_audit.md) of 2026-12-29, which changed no conclusion.

## Answer

**No signal is statistically distinguishable from zero in this sample, alone or combined.** That is not evidence that the effects
do not exist: seven years is too short to detect effects of the size usually reported.

![Estimated rank correlations with 95% intervals](figures/ic_estimates.png)

| Primary test | Mean IC | t | p | Holm-adjusted p | Months positive |
|---|---|---|---|---|---|
| Momentum | -0.003 | -0.17 | 0.86 | 1.00 | 49% |
| Low volatility | 0.000 | -0.01 | 0.99 | 1.00 | 52% |
| Reversal | +0.019 | 1.09 | 0.28 | 0.84 | 54% |

IC is the rank correlation across stocks between a signal and the next month's return.

## What this sample could have detected

With monthly ICs this variable, a true mean IC would need to be about 0.057 for momentum, 0.072 for low volatility and 0.049 for
reversal to be found significant 80% of the time, before correcting for three tests. Smaller effects would usually be missed.

## Secondary tests

None of the 11 passes the Benjamini-Hochberg correction; the smallest adjusted p is 0.71.

- **Low volatility** has its best result after adjusting for market beta (IC +0.038, unadjusted p = 0.09). That is the direction theory
  predicts, since the claim is about return per unit of risk, but it is not significant.
- **Reversal** is unchanged when trading starts a day later (IC +0.022), so closing-price noise does not explain it.
- **Combining the signals does not help**: IC +0.003, and top minus bottom decile -0.14% a month.

## Decile returns

![Average monthly return by decile](figures/decile_returns.png)

| Top minus bottom decile, per month | Mean | t |
|---|---|---|
| Momentum | -0.18% | -0.29 |
| Low volatility | -0.45% | -0.57 |
| Reversal | +0.29% | 0.62 |

These are before trading costs.

## Descriptive results

- **Signals are nearly unrelated.** The largest average correlation is 0.17, between momentum and low volatility.
- **Reversal fades at once.** Its IC is +0.019 in the first month and about zero in the second.
- **Reversal is expensive to trade.** 87% of its top decile changes each month, against 30% for momentum and 11% for low volatility.
- **2020 hurt low volatility.** Its average IC that year was -0.10.

## Is the code right?

A null result can also come from a bug, so the decile spreads were compared with Ken French's published factors, built independently
from a much wider set of stocks. Over the same 83 months, our momentum spread has a correlation of 0.86 with his momentum
factor, and our reversal spread 0.84 with his short-term reversal factor. His averages are also close to zero: +0.09% and +0.21% a month.
Tests confirm that changing any return after the signal date leaves every signal unchanged.

## Limits

- One country, large companies and one seven-year period containing the 2020 crash and rebound.
- No sector adjustment, because the free data has no point-in-time sectors.
- 0.5% of index members are left out in an average month, mostly recent listings and spin-offs with too little history.

## Reproduce

```bash
python scripts/build_benchmark.py 2026-12-24
python scripts/run_factor_tests.py
python scripts/check_against_french.py
python scripts/plot_factor_tests.py
```
