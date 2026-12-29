"""Download raw, adjusted and unmapped bars for every index spell since 2016. Cached and resumable."""
import sys
from concurrent.futures import ThreadPoolExecutor

from efr.data.alpaca import fetch_bars, request_plan
from efr.data.membership import load_intervals


def main(end):
    p = request_plan(load_intervals())
    jobs = []
    for asof, g in p.groupby("asof"):
        s = sorted(g["symbol"].unique())
        jobs += [(s[i:i + 40], adj, asof) for i in range(0, len(s), 40) for adj in ("raw", "all")]
    t = sorted(p["ticker"].unique())
    jobs += [(t[i:i + 40], "raw", "-") for i in range(0, len(t), 40)]
    jobs.append((["SPY"], "raw", ""))
    with ThreadPoolExecutor(6) as ex:
        for k, _ in enumerate(ex.map(lambda j: fetch_bars(*j, end), jobs), 1):
            if k % 50 == 0:
                print(k, "of", len(jobs), flush=True)
    print("done", len(p), "spells")


if __name__ == "__main__":
    main(sys.argv[1])
