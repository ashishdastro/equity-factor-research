"""Sanity check, not a test: do our decile spreads move with Ken French's published factors? Development months only.

Needs the zipped monthly CSVs for F-F_Momentum_Factor, F-F_ST_Reversal_Factor and F-F_Research_Data_Factors in data/raw/french.
"""
import io
import zipfile

import pandas as pd

from efr.config import HOLDOUT_START, RAW, ROOT


def read(name):
    z = zipfile.ZipFile(RAW / "french" / f"{name}.zip")
    lines = z.read(z.namelist()[0]).decode("latin1").splitlines()
    head = next(i for i, x in enumerate(lines) if x.startswith(","))
    rows = [lines[head]]
    for x in lines[head + 1:]:
        if not x[:6].strip().isdigit() or len(x.split(",")[0].strip()) != 6:
            break
        rows.append(x)
    d = pd.read_csv(io.StringIO("\n".join(rows)), index_col=0)
    d.index = pd.PeriodIndex(d.index.astype(str), freq="M")
    d.columns = d.columns.str.strip()
    return d[d.index < HOLDOUT_START.to_period("M")] / 100


if __name__ == "__main__":
    s = pd.read_csv(ROOT / "results/factors/spread_monthly.csv", index_col=0, parse_dates=True)
    s.index = s.index.to_period("M") + 1        # a signal at the end of month t earns the return of month t+1
    f = pd.concat([read("F-F_Momentum_Factor"), read("F-F_ST_Reversal_Factor"), read("F-F_Research_Data_Factors")], axis=1).reindex(s.index)
    print("French columns:", list(f.columns), "| months:", len(f.dropna()))
    for ours, theirs in (("momentum", "Mom"), ("reversal", "ST_Rev"), ("low_volatility", "Mkt-RF")):
        print(f"{ours} vs {theirs}: correlation {s[ours].corr(f[theirs]):.2f} | our mean {s[ours].mean():.4f} | French mean {f[theirs].mean():.4f}")
