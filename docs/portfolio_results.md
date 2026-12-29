# Do portfolios built on the signals make money after costs?

Development period only: trades from 2017-02-01, returns to 2023-12-29, 83 months. Portfolio rules, costs and tests were
[committed](preregistration.md) before any portfolio was run. Numbers include the [data corrections](data_audit.md) of 2026-12-29.

## Answer

**No.** After costs, no long-only portfolio beat an equal-weighted holding of every index member, and every long-short portfolio lost
money. None of these shortfalls is statistically significant either, so the data do not show that the signals are harmful.

![Growth of one dollar in each long-only portfolio](figures/long_only_growth.png)

## Long-only, equal weighted, after costs

| Portfolio | Return a year | Volatility | Sharpe | Worst fall | Turnover a year | Beta |
|---|---|---|---|---|---|---|
| Momentum | 9.5% | 18.5% | 0.50 | -36% | 3.8x | 0.94 |
| Low volatility | 8.9% | 13.5% | 0.58 | -35% | 1.5x | 0.58 |
| Reversal | 7.1% | 29.6% | 0.33 | -55% | 10.6x | 1.47 |
| Combination | 8.0% | 15.5% | 0.47 | -38% | 8.6x | 0.78 |
| *All members, equal weight* | 11.1% | 19.0% | 0.56 | -40% | 0.4x | 1.05 |
| *SPY* | 13.1% | 16.9% | 0.72 | -34% | | 0.96 |

SPY is weighted by company size and the largest companies did best in this period, so the fairer comparison is the equal-weighted row.

**Low volatility did what it says, not more.** It earned less than the universe with much less risk, for about the same Sharpe ratio.

## Long-short, equal weighted, after costs

| Portfolio | Return a year | Volatility | Sharpe | Worst fall | Turnover a year | Beta |
|---|---|---|---|---|---|---|
| Momentum | -8.2% | 23.3% | -0.25 | -61% | 7.8x | -0.66 |
| Low volatility | -11.5% | 30.2% | -0.24 | -72% | 3.7x | -1.10 |
| Reversal | -4.1% | 22.1% | -0.08 | -45% | 21.3x | 0.58 |
| Combination | -8.6% | 18.7% | -0.38 | -66% | 16.7x | -0.53 |

Equal money long and short does not mean market neutral. Low volatility shorts high-beta stocks, so its beta was -1.10 during a rising
market, which explains most of its loss.

## Significance

Of the 8 primary tests, the smallest unadjusted p-value is 0.32, and every Holm-adjusted p-value is 1.00. Of the 10 secondary tests, the
smallest adjusted p-value is 0.64. Weighting by volatility instead of equally changed little.

## Trading costs

![Average return with and without trading costs](figures/cost_effect.png)

Only reversal made money before trading costs. Its break-even cost is about 5 to 7 basis points per trade, below the 10 assumed.
Weekly rebalancing raises the gross return and also the turnover: the long-short version trades 90 times its value a year and goes
from +8.2% to -9.8%. The costs are assumptions. A desk with very low costs could reach a different conclusion about reversal, but its
gross return has not been shown to be significant.

## Where the returns came from

Regressions on Ken French's market, size, value, momentum and short-term reversal factors explain 62% to 94% of the monthly
variation in the eight equal-weighted monthly portfolios. The portfolios load on the factors they should:
momentum long-short has a momentum loading of 1.06, and reversal long-short a reversal loading of 1.55. No equal-weighted monthly
portfolio has a statistically significant alpha.

**Sectors** (today's labels, so approximate): low volatility held 20 points more in utilities and 14 more in consumer staples than the
universe, and 10 less in technology. Momentum held 9 points more in technology. Labels cover 68% to 93% of portfolio weight.

## Limits

- Costs do not vary by stock, trade size or market stress. True costs in March 2020 were probably higher.
- Shorts are assumed always available at 0.5% a year.
- Treating failures as a 50% loss instead of 100% changes no result by more than 0.2 points a year.

## Reproduce

```bash
python scripts/run_portfolios.py
python scripts/plot_portfolios.py
```
