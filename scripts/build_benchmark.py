"""Save SPY total returns for development only. Usage: python scripts/build_benchmark.py END"""
import sys

from efr.config import PROCESSED
from efr.data.alpaca import fetch_bars
from efr.holdout import development_only

b = fetch_bars(["SPY"], "all", "", sys.argv[1])["SPY"]
b["ret"] = b["close"].pct_change()
development_only(b)[["date", "ret"]].to_parquet(PROCESSED / "spy_development.parquet", index=False)
