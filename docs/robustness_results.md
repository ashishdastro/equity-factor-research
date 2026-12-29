# Does the conclusion depend on regime, lookback or design?

Development period only, 83 months from 2017 to 2023. All 31 checks were [fixed in writing](preregistration.md) before they were run. Numbers
include the [data corrections](data_audit.md) of 2026-12-29.

## Answer

**The null result is robust.** After correcting for the 31 checks, nothing is significant; the smallest adjusted p-value is 0.33. The best of
the 12 signal variants (reversal, t = 0.97) is what the best of 12 useless signals would often show: reality-check p = 0.57.

## Regimes: the most interesting pattern, not proof

![Mean IC by market regime](figures/regimes.png)

| Difference in mean IC | Estimate | Unadjusted p | Adjusted p |
|---|---|---|---|
| Momentum, volatile minus calm | -0.086 | 0.02 | 0.33 |
| Reversal, volatile minus calm | +0.066 | 0.04 | 0.41 |
| Reversal, rising minus falling | -0.115 | 0.02 | 0.33 |

Three of eight regime comparisons have an unadjusted p-value below 0.05. They tell one economic story: when markets are stressed,
prices overshoot and bounce back, which would help reversal and hurt momentum. Published research reports similar patterns. Here the evidence is
weak: only 17 months were in a falling market, 9 of them in 2022, and no difference survives correction. The pattern was later tested on 1963 to 2017 and [not confirmed](long_history_results.md).

## Lookbacks

No alternative changes the picture. Mean ICs range from -0.004 (momentum including the latest month) to +0.011 (63-day volatility), and the
smallest unadjusted p-value is 0.66.

## Portfolio designs

None of the 12 is significant after costs.

- **Beta scaling mattered most for low volatility.** With both sides scaled to a market beta of one, its long-short return moved from
  -0.60% to +0.40% a month (t = 0.63). Most of the original loss was a bet against a rising market.
- **A buffer cuts trading, not the shortfall.** Letting stocks stay until they leave the top 30% halved momentum's turnover, from
  3.8 to 1.9 times a year, but returns still trailed the universe.
- **Quintiles** gave the same conclusion as deciles.

## Walk-forward: fitting to the past made things worse

![Walk-forward mean IC by method](figures/walk_forward.png)

Picking the past winner had the lowest later IC, -0.043. It switched back and forth between 3-month momentum and reversal, 17 times
in all. Weighting by past IC (-0.021) and ridge regression (-0.027) also did worse than simple equal weights (-0.012) over the same 59
months. None of these is significantly different from zero, but there is no sign that fitting helps when the signals are this weak.

## Limits

- Regime definitions are simple, and seven years holds few separate regimes.
- The checks overlap, so they are not 31 independent pieces of evidence.
- Passing robustness here means the *lack* of a finding is stable. It does not show that the factors never work.

## Reproduce

```bash
python scripts/run_robustness.py
python scripts/plot_robustness.py
```
