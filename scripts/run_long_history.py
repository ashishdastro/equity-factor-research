"""Longer-history tests, as specified in docs/preregistration.md. Needs Ken French's zipped CSVs in data/raw/french.

python scripts/run_long_history.py french            published portfolios from 1926
python scripts/run_long_history.py stocks DIR        S&P 500 stocks 2010-2016; DIR holds prices.parquet and membership_intervals.parquet from sp500-data
"""
import io
import sys
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
from run_holdout import evaluate

from efr.config import RAW, ROOT
from efr.evaluation.performance import attribution
from efr.evaluation.stats import adjust, mean_difference, newey_west_mean

OUT = ROOT / "results" / "long_history"
OURS = pd.Period("2017-02", "M")            # first month of our own sample


def french(name: str) -> pd.DataFrame:
    """First table of the file, as decimals. Missing codes become NaN."""
    z = zipfile.ZipFile(RAW / "french" / f"{name}.zip")
    lines = z.read(z.namelist()[0]).decode("latin1").splitlines()
    head = next(i for i, x in enumerate(lines) if x.startswith(","))
    end = next((i for i in range(head + 1, len(lines)) if not lines[i].split(",")[0].strip().isdigit()), len(lines))
    d = pd.read_csv(io.StringIO("\n".join(lines[head:end])), index_col=0)
    d.columns = d.columns.str.strip()
    d.index = d.index.astype(str).str.strip()
    return d.where(d > -99) / 100


def months(d):
    return d.set_axis(pd.PeriodIndex(d.index, freq="M"))


def published():
    mom, rev, var = (months(french(f"25_Portfolios_ME_{x}")) for x in ("Prior_12_2", "Prior_1_0", "VAR_5x5"))
    s = pd.DataFrame({"momentum": mom.iloc[:, 24] - mom.iloc[:, 20], "low_volatility": var.iloc[:, 20] - var.iloc[:, 24], "reversal": rev.iloc[:, 20] - rev.iloc[:, 24]})
    print("columns used:", mom.columns[[20, 24]].tolist(), rev.columns[[20, 24]].tolist(), var.columns[[20, 24]].tolist())
    s["combination"] = s.mean(axis=1, skipna=False)
    ff = months(french("F-F_Research_Data_Factors"))
    before = s["1963-07":str(OURS - 1)]

    primary = pd.DataFrame({k: newey_west_mean(before[k]) for k in ("momentum", "low_volatility", "reversal")}).T
    primary["p_holm"] = adjust(primary["p"], "holm")

    day = french("F-F_Research_Data_Factors_daily")
    r = (day["Mkt-RF"] + day["RF"]).set_axis(pd.to_datetime(day.index))
    vol, level = r.rolling(63).std(), (1 + r).cumprod()
    state = pd.DataFrame({"volatile": vol > vol.expanding(252).median().shift(1), "rising": level > level.rolling(200).mean()})
    state = state.groupby(state.index.to_period("M")).last()
    state.index += 1                         # known at the end of the previous month
    reg = {}
    for k, v in (("momentum", "volatile"), ("reversal", "volatile"), ("reversal", "rising")):
        reg[f"{k}: {v} minus other"] = mean_difference(before[k], state[v].reindex(before.index))
    reg = pd.DataFrame(reg).T
    reg["p_holm"] = adjust(reg["p"], "holm")

    sec = {}
    for k in ("momentum", "low_volatility", "reversal"):
        a = attribution(before[k], ff[["Mkt-RF"]])
        d = pd.concat([before[k], ff["Mkt-RF"]], axis=1).dropna()
        sec[f"market-adjusted: {k}"] = {**newey_west_mean(before[k] - a["Mkt-RF"] * d["Mkt-RF"]), "mean": a["alpha"], "t": a["alpha_t"], "beta": a["Mkt-RF"]}
    sec["combination"] = newey_west_mean(before["combination"])
    for k, start in (("momentum", "1993-04"), ("reversal", "1990-08"), ("low_volatility", "2006-03")):
        sec[f"after publication: {k}"] = newey_west_mean(before.loc[start:, k])
    cost = pd.read_csv(ROOT / "results/portfolios/performance.csv", index_col=0)["annual_cost"]
    for k in ("momentum", "low_volatility", "reversal"):
        sec[f"after costs: {k}"] = newey_west_mean(before[k] - cost[f"{k} | long_short | equal"] / 12)
    for k in ("momentum", "low_volatility", "reversal"):
        sec[f"2017 to 2026: {k}"] = newey_west_mean(s.loc[str(OURS):, k])
    for k in ("momentum", "reversal"):
        sec[f"before July 1963: {k}"] = newey_west_mean(s.loc[:"1963-06", k])
    sec = pd.DataFrame(sec).T
    # the alpha's own p-value, from its t-statistic
    from scipy.stats import t as tdist
    a = sec.index.str.startswith("market-adjusted")
    sec.loc[a, "p"] = 2 * tdist.sf(sec.loc[a, "t"].abs(), sec.loc[a, "months"] - 2)
    sec["p_bh"] = adjust(sec["p"], "fdr_bh")

    decade = s["1963-07":].groupby(s["1963-07":].index.year // 10 * 10).mean() * 12
    ours = pd.read_csv(ROOT / "results/factors/spread_monthly.csv", index_col=0, parse_dates=True)
    ours.index = ours.index.to_period("M") + 1
    check = pd.Series({k: ours[k].corr(s[k].reindex(ours.index)) for k in ours}, name="correlation").to_frame()
    return {"french_primary": primary, "french_regimes": reg, "french_secondary": sec, "french_by_decade": decade, "french_check": check, "french_spreads": s}


def stocks(folder: Path):
    p = pd.read_parquet(folder / "prices.parquet", columns=["date", "ticker", "adj_close", "source"])
    m = pd.read_parquet(folder / "membership_intervals.parquet")
    p = p[p["date"].between("2008-06-01", "2017-01-31") & p["ticker"].isin(m["ticker"])].sort_values(["ticker", "date"])
    p["ret"] = p.groupby("ticker")["adj_close"].pct_change(fill_method=None)
    licensed = p["source"].str.contains("crsp")
    # a return needs both closes from a source we can use
    p.loc[licensed | licensed.groupby(p["ticker"]).shift(1, fill_value=False) | p["source"].eq("carried-patch"), "ret"] = np.nan
    p["in_index"] = False
    for r in m.itertuples():
        p.loc[(p["ticker"] == r.ticker) & (p["date"] >= r.start) & (pd.isna(r.end) | (p["date"] < r.end)), "in_index"] = True
    q = p[p["in_index"]]
    cover = 1 - q["source"].str.contains("crsp").groupby(q["date"].dt.year).mean()
    p = p[~licensed]
    days = p["date"].drop_duplicates()
    last = p.groupby("ticker")["date"].max()
    last = last[last < days.max() - pd.Timedelta(days=5)]
    exits = pd.DataFrame({"last_date": last, "final_return": 0.0}).rename_axis("security_id")
    p = p.rename(columns={"ticker": "security_id"})
    out = evaluate(p[["date", "security_id", "in_index", "ret"]], exits, pd.Timestamp("2010-01-01"))
    out = {f"stocks_{k}": v for k, v in out.items()}
    out["stocks_coverage"] = cover.rename("share_priced_without_crsp").to_frame()
    names = ["momentum", "low_volatility", "reversal", "combination"]
    ics = [out["stocks_ic_monthly"], *(pd.read_csv(ROOT / f"results/{f}/ic_monthly.csv", index_col=0, parse_dates=True) for f in ("factors", "holdout_corrected"))]
    pooled = pd.concat([x[names] for x in ics])
    out["pooled_ic"] = pd.DataFrame({k: newey_west_mean(pooled[k]) for k in names}).T
    return out


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for k, v in (published() if sys.argv[1] == "french" else stocks(Path(sys.argv[2]))).items():
        v.to_csv(OUT / f"{k}.csv")
        if "monthly" not in k and k != "french_spreads":
            print(f"\n{k}\n", v.astype(float).round(4).to_string())
