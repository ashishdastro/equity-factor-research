# Equity factor research and portfolio construction

Do momentum, low volatility and short-term reversal predict US stock returns once survivorship bias, look-ahead bias,
trading costs and multiple testing are handled?

**[Read the research report (PDF)](report/factor_research_report.pdf)**, or [step through the main results in a notebook](notebooks/main_results.ipynb), which runs without price data.

**Status:** all tests are done. The dataset passes the [data audit](docs/data_audit.md) with stated limits. In the 2017 to
2023 development period, [none of the three signals](docs/factor_results.md) is statistically distinguishable from zero, and the sample
is too short to rule out effects of the usual size. [Portfolios built on them](docs/portfolio_results.md) did not beat an equal-weighted
holding of all members after costs. That conclusion [holds across regimes, lookbacks and
designs](docs/robustness_results.md). The [holdout test](docs/holdout_results.md) on 2024 to
2026 data, run once, confirms it. Design choices are fixed in
[preregistration](docs/preregistration.md).

**Longer history:** on published portfolios from 1963 to 2017, [momentum is significant](docs/long_history_results.md) before costs, but not after estimated costs or
since its publication. Low volatility and reversal are not significant.

```bash
pip install -e ".[dev]"
pytest
python scripts/audit_yahoo.py                          # why Yahoo was rejected; a few minutes, then cached
# Needs free Alpaca keys in APCA_API_KEY_ID and APCA_API_SECRET_KEY
python scripts/download_alpaca.py 2026-12-24           # a few minutes, resumable
python scripts/download_corporate_actions.py 2026-12-24
python scripts/build_and_audit_panel.py 2026-12-24
python scripts/build_exits.py 2026-12-24
```

| Path | Contents |
|---|---|
| `src/efr/data/membership.py` | Who was in the index on any day |
| `src/efr/data/yahoo.py` | Yahoo daily bars (prototype source) |
| `src/efr/data/audit.py` | Coverage and company-identity checks |
| `src/efr/data/alpaca.py`, `panel.py` | Prices including delisted stocks; corrected returns; one id per company |
| `src/efr/factors/` | The three signals |
| `src/efr/portfolio/` | Portfolio weights, cost model, daily backtest |
| `src/efr/evaluation/` | Forward returns, significance tests, performance and attribution |
| `src/efr/holdout.py` | Seals the holdout and logs access |
| `scripts/build_report.py` | Rebuilds the report from `results/`; needs `pip install -e ".[report]"` |
| `data/reference/` | Pinned membership data (MIT, see licence file) and identity review |

Downloaded prices are not committed.

Ashish Mishra: [US Chess profile](https://ratings.uschess.org/player/16280074)
