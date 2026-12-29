"""Download Yahoo daily bars for every S&P 500 member since 1996 and measure what is missing.

Reports coverage only. It computes no returns, so it reveals nothing about the holdout.
"""
from concurrent.futures import ThreadPoolExecutor

import pandas as pd

from efr.config import PROCESSED, RAW, REFERENCE
from efr.data import yahoo
from efr.data.audit import names_agree, spell_coverage, yearly_coverage
from efr.data.membership import latest_ticker, load_intervals, load_renames

OUT = RAW / "yahoo"


def get(symbol: str):
    f, m = OUT / f"{symbol}.parquet", OUT / f"{symbol}.name"
    if not m.exists():
        bars, meta = yahoo.fetch(symbol)
        if len(bars):
            bars.to_parquet(f)
        m.write_text(meta.get("longName") or meta.get("shortName") or "")
    dates = pd.DatetimeIndex(pd.read_parquet(f, columns=["date"])["date"]) if f.exists() else pd.DatetimeIndex([])
    return symbol, dates, m.read_text()


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    PROCESSED.mkdir(parents=True, exist_ok=True)
    iv, rn = load_intervals(), load_renames()
    iv["symbol"] = [latest_ticker(t, e, rn) for t, e in zip(iv.ticker, iv.end_date)]

    failed, prices, names = [], {}, {}
    with ThreadPoolExecutor(6) as ex:
        futures = {s: ex.submit(get, s) for s in sorted(set(iv.symbol) | {"SPY"})}
        for s, fut in futures.items():
            try:
                _, prices[s], names[s] = fut.result()
            except Exception as e:
                failed.append((s, repr(e)))
    if failed:
        print(f"{len(failed)} downloads failed (not counted as missing):", failed[:5])
    cal = prices["SPY"]
    cal = cal[cal >= "1996-01-02"]

    iv["yahoo_name"] = iv.symbol.map(names).fillna("")
    iv["found"] = iv.symbol.map(lambda s: len(prices.get(s, [])) > 0)
    # Automatic name match, overridden by hand-reviewed cases (renamed companies and reused symbols)
    review = pd.read_csv(REFERENCE / "yahoo_identity_review.csv", keep_default_na=False)
    verdict = {(r.ticker, r.company): r.same_company == "yes" for r in review.itertuples()}
    iv["name_ok"] = [verdict.get((t, c), names_agree(c, y))
                     for t, c, y in zip(iv.ticker, iv.company, iv.yahoo_name)]
    cov = [spell_coverage(a, b, prices.get(s, pd.DatetimeIndex([])), cal)
           for a, b, s in zip(iv.start_date, iv.end_date, iv.symbol)]
    iv["days"], iv["priced"] = zip(*cov)
    iv.to_csv(PROCESSED / "yahoo_spells.csv", index=False)

    naive = yearly_coverage(iv.assign(usable=True), prices, cal).set_index("year")
    strict = yearly_coverage(iv.assign(usable=iv.name_ok), prices, cal).set_index("year")
    t = pd.DataFrame({"any_price": naive.coverage, "price_for_right_company": strict.coverage})
    t.to_csv(PROCESSED / "yahoo_coverage_by_year.csv")
    print((t * 100).round(1).to_string())
    wrong = iv[(iv.priced > 0) & ~iv.name_ok]
    print(f"\nspells {len(iv)}, symbols {iv.symbol.nunique()}, symbols found {iv[iv.found].symbol.nunique()}")
    print(f"spells with prices but a different company name: {len(wrong)}")
    print(wrong[["ticker", "symbol", "company", "yahoo_name", "start_date", "end_date"]].head(60).to_string())


if __name__ == "__main__":
    main()
