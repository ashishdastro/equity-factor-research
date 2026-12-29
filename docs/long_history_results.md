# Does a longer history change the answer?

The tests were [committed](preregistration.md) before they were run. They cover July 1963 to January 2017, the years before our own sample.

## Answer

**For momentum, yes. For low volatility and reversal, no.** Among the largest US stocks, momentum winners beat losers by 0.58% a month before costs, and that
passes the correction for three tests. After estimated trading costs, or counting only the years since it was widely published, the evidence is no longer significant.

![Running total of monthly spreads since 1963](figures/long_history.png)

## Published portfolios, July 1963 to January 2017

Ken French's largest size group, top fifth minus bottom fifth, value weighted, 643 months, before costs.

| Primary test | Spread a month | t | p | Holm-adjusted p |
|---|---|---|---|---|
| Momentum | +0.58% | 2.44 | 0.015 | 0.045 |
| Low volatility | -0.03% | -0.14 | 0.89 | 0.89 |
| Reversal | +0.29% | 1.71 | 0.088 | 0.18 |

**Only one of 15 secondary tests survives correction**, momentum's market-adjusted return (+0.69% a month, t = 2.97, adjusted p = 0.046).

| Spread a month (t) | Momentum | Low volatility | Reversal |
|---|---|---|---|
| Market-adjusted | +0.69% (2.97) | +0.36% (2.14) | +0.17% (1.03) |
| After estimated costs | +0.41% (1.72) | -0.13% (-0.61) | -0.11% (-0.65) |
| Since publication, to January 2017 | +0.36% (0.91) | +0.14% (0.26) | +0.21% (0.78) |
| February 2017 to October 2026 | +0.36% (0.57) | -0.77% (-1.20) | -0.29% (-0.49) |
| Before July 1963 | +0.63% (1.73) | | +0.42% (1.57) |

- **Low volatility** pays only after adjusting for market risk, and that does not survive correction (adjusted p = 0.16).
- **Costs** use the 10 basis points and turnover of our own long-short portfolios. Real costs before about 2001 were much higher, so these figures flatter the
  signals.
- **The equal average** of the three earned +0.28% a month (t = 2.52, adjusted p = 0.09).

## The regime pattern was not confirmed

The 2017 to 2023 data suggested that reversal does better in stressed markets and momentum in calm ones. Over 1963 to January 2017 all three differences had the
expected sign, but none is significant.

| Difference in monthly spread | Estimate | t | Holm-adjusted p |
|---|---|---|---|
| Momentum, volatile minus calm | -0.60% | -1.32 | 0.37 |
| Reversal, volatile minus calm | +0.34% | 1.12 | 0.37 |
| Reversal, rising minus falling | -0.85% | -1.74 | 0.25 |

## Individual S&P 500 stocks, 2010 to 2016

The same IC test as in the main study, on 85 earlier months.

| Mean IC | 2010 to 2016 | t | All 204 months, 2010 to 2026 | t |
|---|---|---|---|---|
| Momentum | +0.012 | 0.64 | +0.008 | 0.63 |
| Low volatility | +0.006 | 0.21 | 0.000 | 0.01 |
| Reversal | +0.019 | 1.28 | +0.011 | 1.09 |

Nothing is significant (smallest Holm-adjusted p = 0.62), and none of the nine secondary tests is either (all adjusted p = 0.90).

## The suggested dataset

[sp500-data](https://github.com/Johnbrick123/sp500-data) was compared with our prices on 1.39 million shared member-days from 2016 to 2026.

- **It is accurate where we could check it.** After the corrections below, 7 returns differ by more than 2 percentage points.
- **It found errors in our data**: three missed spin-offs, several wrong dividends and hundreds of closes that were off for a day, mostly in March 2020. They
  are fixed, every test was rerun, and no conclusion changed. See the [data audit](data_audit.md).
- **Its early history was not used.** Almost every price before 1995, and about half in 1996, comes from CRSP by way of an upload to Kaggle. CRSP says
  [non-subscribers need its permission](https://www.crsp.org/policies-statements/). Those rows were removed before testing.

## Limits

- These effects were discovered on data from these years, so the long sample favours them. It is not an unseen test.
- The published portfolios use the largest fifth of US stocks by New York Stock Exchange size cut-offs, not the S&P 500, and weight by size. Their spreads correlate 0.62 to 0.80 with
  ours over the shared months. Their low-volatility sort uses 60 days, ours 252.
- The 2010 to 2016 stock data lacks up to 4.7% of member-days a year, nearly all companies that later left the index, so some survivorship bias remains.
- That stock data includes Yahoo and Tiingo prices passed on by a third party. Only results are published here.

## Reproduce

Put Ken French's zipped CSV files in `data/raw/french`, then:

```bash
python scripts/run_long_history.py french
python scripts/run_long_history.py stocks DIR     # DIR holds the two parquet files from sp500-data
python scripts/plot_long_history.py
```
