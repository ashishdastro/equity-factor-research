"""Download corporate actions for every index ticker since 2016. Usage: python scripts/download_corporate_actions.py END"""
import sys
from concurrent.futures import ThreadPoolExecutor

import pandas as pd

from efr.config import RAW
from efr.data.alpaca import _pages, request_plan
from efr.data.membership import load_intervals


def main(end):
    p = request_plan(load_intervals())
    s = sorted(set(p["ticker"]) | set(p["symbol"]))
    jobs = [(s[i:i + 40], y) for i in range(0, len(s), 40) for y in range(2016, int(end[:4]) + 1)]

    def one(job):
        symbols, y = job
        q = {"symbols": ",".join(symbols), "start": f"{y}-01-01", "end": min(f"{y}-12-31", end), "limit": 1000}
        return [r | {"type": t} for page in _pages("/v1/corporate-actions", q, "corporate_actions") for t, rs in page.items() for r in rs]

    with ThreadPoolExecutor(6) as ex:
        rows = [r for part in ex.map(one, jobs) for r in part]
    d = pd.DataFrame(rows).drop_duplicates("id")
    RAW.mkdir(parents=True, exist_ok=True)
    d.to_parquet(RAW / "corporate_actions.parquet")
    print(d["type"].value_counts().to_string())


if __name__ == "__main__":
    main(sys.argv[1])
