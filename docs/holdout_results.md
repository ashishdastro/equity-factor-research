# Final test on unseen data, 2024 to 2026

The holdout was opened once, on 2026-12-29, after the [specification](preregistration.md) and the [script](../scripts/run_holdout.py) had been
published. It covers 36 forward months, ending on 2026-12-24. Every opening is recorded in the [access log](holdout_access.log).

## Answer

**The holdout confirms the development result: no signal reliably predicted returns.**

![Mean IC in development and holdout](figures/holdout.png)

| Primary test | Development IC | Holdout IC | Holdout t | Holdout p | Holm-adjusted p |
|---|---|---|---|---|---|
| Momentum | -0.003 | +0.023 | 0.87 | 0.39 | 0.83 |
| Low volatility | 0.000 | -0.012 | -0.34 | 0.74 | 0.83 |
| Reversal | +0.019 | -0.025 | -1.10 | 0.28 | 0.83 |

Reversal, the best signal in development, was the worst in the holdout. Picking it on past results would have been a mistake.

## Portfolios after costs

| Equal-weighted portfolio | Return a year | Volatility | Worst fall | Monthly gap to universe, or return for long-short | t |
|---|---|---|---|---|---|
| Momentum, long-only | 22.2% | 23.2% | -29% | +0.79% | 1.03 |
| Low volatility, long-only | 9.3% | 11.9% | -11% | -0.29% | -0.72 |
| Reversal, long-only | 8.0% | 13.5% | -21% | -0.38% | -0.84 |
| Combination, long-only | 7.7% | 12.0% | -16% | -0.42% | -1.58 |
| Momentum, long-short | 10.4% | 27.3% | -41% | +1.12% | 1.08 |
| Low volatility, long-short | -15.5% | 29.5% | -64% | -1.02% | -0.80 |
| Reversal, long-short | -8.9% | 23.5% | -48% | -0.55% | -0.54 |
| Combination, long-short | -6.8% | 18.5% | -39% | -0.44% | -0.61 |
| *All members, equal weight* | 13.3% | 11.3% | -18% | | |

SPY returned 17.7% a year over the same period.

**Momentum's 22.2% a year is not evidence of skill.** It came with twice the universe's volatility, its monthly gap has t = 1.03, and it
trailed the universe in development. None of the nine secondary tests is significant after correction; the smallest adjusted p is 0.67.

## Corrections after opening

**Honeywell.** A check of large returns after the first run found +45.5% on 2026-06-29. That day it spun off Honeywell Aerospace
and also combined every two shares into one ([company notice](https://www.honeywell.com/us/en/news/press-releases/2026/06/honeywell-board-of-directors-sets-record-date-and-announces-expected-timing-for-spin-off-of-honeywell-aerospace-and-honeywell-reverse-stock-split)),
and our automatic rule missed the share combination. The correct return is -3.5%.

**27 more returns.** A later comparison with an independent dataset led to a [rule-based correction](data_audit.md) of the whole panel. In the holdout it
changed 27 returns, such as a $90 TransDigm dividend that the vendor had counted twice.

The tables above use the corrected data. The specification did not change, and neither did any conclusion: against the first run, the largest change in a
primary IC is 0.0002. The first run is kept in `results/holdout`, the current one in `results/holdout_corrected`, and every run is in the access log.

## Limits

Three years is a small sample. The intervals are wide enough to include useful effects as well as none, so this test can fail to
confirm a signal but cannot rule one out.
