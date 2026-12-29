# Final test on unseen data, 2024 to 2026

The holdout was opened once, on 2026-12-29, after the [specification](preregistration.md) and the [script](../scripts/run_holdout.py) had been
published. It covers 36 forward months, ending on 2026-12-24. Every opening is recorded in the [access log](holdout_access.log).

## Answer

**The holdout confirms the development result: no signal reliably predicted returns.**

![Mean IC in development and holdout](figures/holdout.png)

| Primary test | Development IC | Holdout IC | Holdout t | Holdout p | Holm-adjusted p |
|---|---|---|---|---|---|
| Momentum | -0.003 | +0.023 | 0.87 | 0.39 | 0.84 |
| Low volatility | -0.001 | -0.012 | -0.34 | 0.74 | 0.84 |
| Reversal | +0.019 | -0.025 | -1.10 | 0.28 | 0.84 |

Reversal, the best signal in development, was the worst in the holdout. Picking it on past results would have been a mistake.

## Portfolios after costs

| Equal-weighted portfolio | Return a year | Volatility | Worst fall | Monthly gap to universe, or return for long-short | t |
|---|---|---|---|---|---|
| Momentum, long-only | 21.8% | 23.0% | -29% | +0.76% | 1.01 |
| Low volatility, long-only | 9.3% | 11.9% | -11% | -0.29% | -0.72 |
| Reversal, long-only | 8.0% | 13.5% | -21% | -0.38% | -0.83 |
| Combination, long-only | 7.6% | 12.0% | -16% | -0.43% | -1.63 |
| Momentum, long-short | 9.8% | 27.2% | -41% | +1.08% | 1.04 |
| Low volatility, long-short | -15.5% | 29.5% | -64% | -1.02% | -0.80 |
| Reversal, long-short | -8.9% | 23.5% | -48% | -0.55% | -0.54 |
| Combination, long-short | -7.1% | 18.5% | -39% | -0.46% | -0.63 |
| *All members, equal weight* | 13.3% | 11.3% | -18% | | |

SPY returned 17.7% a year over the same period.

**Momentum's 21.8% a year is not evidence of skill.** It came with twice the universe's volatility, its monthly gap has t = 1.01, and it
trailed the universe in development. None of the nine secondary tests is significant after correction; the smallest adjusted p is 0.67.

## One correction after opening

A check of large returns after the first run found one error: Honeywell showed +45.5% on 2026-06-29. That day it spun off Honeywell Aerospace
and also combined every two shares into one ([company notice](https://www.honeywell.com/us/en/news/press-releases/2026/06/honeywell-board-of-directors-sets-record-date-and-announces-expected-timing-for-spin-off-of-honeywell-aerospace-and-honeywell-reverse-stock-split)),
and our automatic rule missed the share combination. The correct return is -3.5%.

The tables above use the corrected data. The specification did not change, and neither did any conclusion: the largest change in a
primary IC was 0.0003. The original run is kept in `results/holdout`, the corrected one in `results/holdout_corrected`.

Of 363,887 holdout returns that could be compared with Yahoo, 8 others differ by more than 2 points. They were left as they are, because
the sources disagree and none was shown to be wrong.

## Limits

Three years is a small sample. The intervals are wide enough to include useful effects as well as none, so this test can fail to
confirm a signal but cannot rule one out.
