"""List every security whose prices stop, why, and the final return a holder should book.

Rule fixed before any signal work: a failure returns -100% after the last close; any other exit returns 0% after it.
Usage: python scripts/build_exits.py END
"""
import sys

import pandas as pd

from efr.config import HOLDOUT_START, PROCESSED, RAW, REFERENCE

# Listed companies whose shareholders were wiped out, or nearly so, after trading stopped
FAILURES = {"SIVB": "Silicon Valley Bank seized 2023-03-10", "SBNY": "Signature Bank seized 2023-03-12",
            "FRC": "First Republic seized 2023-05-01"}


def main(end):
    p = pd.read_parquet(PROCESSED / "prices_including_holdout_SEALED.parquet")
    p["label"] = p.groupby("security_id")["ticker"].ffill()
    last = p.groupby("security_id").tail(1)
    high = p.groupby("security_id")["adj_close"].apply(lambda s: s.tail(250).max())
    last = last[last["date"] < pd.Timestamp(end) - pd.Timedelta(days=10)].copy()
    last["below_high"] = last["adj_close"] / last["security_id"].map(high) - 1

    ca = pd.read_parquet(RAW / "corporate_actions.parquet")
    ca = ca[ca["type"].str.contains("merger|worthless|redemption")].copy()
    ca["when"] = pd.to_datetime(ca["effective_date"].fillna(ca["process_date"]))
    rows = []
    for r in last.itertuples():
        m = ca[(ca["acquiree_symbol"] == r.label) & ((ca["when"] - r.date).dt.days.between(-5, 30))]
        cash = m["rate"].iloc[0] if len(m) and m["type"].iloc[0] == "cash_mergers" else None
        fail = r.label in FAILURES or r.below_high < -0.8
        rows.append({"security_id": r.security_id, "ticker": r.label, "last_date": r.date, "last_close": r.close, "in_index_at_end": r.in_index,
                     "vendor_action": m["type"].iloc[0] if len(m) else "", "cash_terms": cash, "below_1y_high": r.below_high,
                     "exit": "failure" if fail else "acquired or other", "final_return": -1.0 if fail else 0.0})
    x = pd.DataFrame(rows).sort_values("last_date")
    x.to_csv(PROCESSED / "exits.csv", index=False)
    dev = x[x["last_date"] < HOLDOUT_START]
    print("exits", len(x), "| development", len(dev), "| with a vendor action", (x.vendor_action != "").sum())
    print(x.groupby("exit").size().to_string())
    c = dev[dev["cash_terms"].notna()]
    gap = (c["cash_terms"] / c["last_close"] - 1).abs()
    print(f"\ncash deals {len(c)}: last close within 1% of the cash terms for {(gap < .01).sum()}; larger gaps:\n",
          c[gap >= .01][["ticker", "last_date", "last_close", "cash_terms"]].to_string())
    print("\nfailures (development):\n", dev[dev.exit == "failure"][["ticker", "last_date", "last_close", "in_index_at_end", "below_1y_high"]].to_string())
    o = dev[(dev.vendor_action == "") & (dev.exit != "failure")]
    print("\nno vendor action and not a failure:", len(o), "\n", o[["ticker", "last_date", "last_close", "in_index_at_end", "below_1y_high"]].to_string())


if __name__ == "__main__":
    main(sys.argv[1])
