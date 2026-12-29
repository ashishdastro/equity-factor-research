# Equity factor research and portfolio construction

Do momentum, low volatility and short-term reversal predict US stock returns once survivorship bias, look-ahead bias,
trading costs and multiple testing are handled?

**Status:** stage 1, data, is complete: the dataset passes the [data audit](docs/data_audit.md) with stated limits. No factor
results yet. Design choices are fixed in [preregistration](docs/preregistration.md).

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
| `src/efr/holdout.py` | Seals the holdout and logs access |
| `data/reference/` | Pinned membership data (MIT, see licence file) and identity review |

Downloaded prices are not committed.
