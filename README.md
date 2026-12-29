# Equity factor research and portfolio construction

Do momentum, low volatility and short-term reversal predict US stock returns once survivorship bias, look-ahead bias,
trading costs and multiple testing are handled?

**Status:** stage 1, data. No factor results yet. Factor work starts only when a price source passes the
[data audit](docs/data_audit.md). Design choices are fixed in [preregistration](docs/preregistration.md).

```bash
pip install -e ".[dev]"
pytest
python scripts/audit_yahoo.py   # a few minutes the first time, then cached
```

| Path | Contents |
|---|---|
| `src/efr/data/membership.py` | Who was in the index on any day |
| `src/efr/data/yahoo.py` | Yahoo daily bars (prototype source) |
| `src/efr/data/audit.py` | Coverage and company-identity checks |
| `src/efr/holdout.py` | Seals the holdout and logs access |
| `data/reference/` | Pinned membership data (MIT, see licence file) and identity review |

Downloaded prices are not committed.
