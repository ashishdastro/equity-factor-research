"""The single holdout test. The specification is in docs/preregistration.md.

python scripts/run_holdout.py --rehearse          uses 2022-2023 development data and checks against known results
python scripts/run_holdout.py --open "reason"     opens the sealed holdout and logs it; refuses to run twice
python scripts/run_holdout.py --corrected "why"   same test after a documented data correction; saved separately and logged
"""
import sys

import pandas as pd

from efr.config import HOLDOUT_START, PROCESSED, ROOT
from efr.data.alpaca import fetch_bars
from efr.evaluation.forward import forward_return
from efr.evaluation.performance import monthly, summary
from efr.evaluation.stats import adjust, newey_west_mean, rank_ic
from efr.factors.signals import SIGNALS, month_ends, standardize
from efr.holdout import LOG, development_only, open_holdout
from efr.portfolio.backtest import run
from efr.portfolio.construct import decile_weights
from efr.portfolio.costs import CostModel

NAMES = [*SIGNALS, "combination"]
COLS = ["date", "security_id", "ticker", "in_index", "ret"]


def evaluate(p: pd.DataFrame, exits: pd.DataFrame, start: pd.Timestamp) -> dict[str, pd.DataFrame]:
    """Every forward month that begins on or after `start`; earlier rows of p only feed the signals."""
    ret = p.pivot(index="date", columns="security_id", values="ret")
    member = p.pivot(index="date", columns="security_id", values="in_index").fillna(False).astype(bool)
    ends = month_ends(ret.index)
    first = ends.get_loc(ends[ends < start][-1])
    ic, targets = [], {(k, s): {} for k in NAMES for s in ("long_only", "long_short")} | {("universe", "long_only"): {}}
    for t in range(first, len(ends) - 1):
        day, trade = ends[t], ret.index[ret.index.get_loc(ends[t]) + 1]
        live = member.columns[member.loc[day]]
        z = pd.DataFrame({k: f(ret, ends, t)[live] for k, f in SIGNALS.items()}).dropna().apply(standardize)
        z["combination"] = z.mean(axis=1)
        fwd = forward_return(ret, day, ends[t + 1], exits)[z.index]
        ic.append({"date": day, "members": len(live), "used": len(z), **{k: rank_ic(z[k], fwd) for k in NAMES}})
        for k in NAMES:
            for s in ("long_only", "long_short"):
                targets[k, s][trade] = decile_weights(z[k], s == "long_short")
        targets["universe", "long_only"][trade] = pd.Series(1 / len(live), live)
    ic = pd.DataFrame(ic).set_index("date")
    res = {k: run(v, ret, exits, CostModel()) for k, v in targets.items()}
    m = {k: monthly(v["net"]) for k, v in res.items()}

    primary = pd.DataFrame({k: newey_west_mean(ic[k]) for k in SIGNALS}).T
    primary["p_holm"], primary["share_positive"] = adjust(primary["p"], "holm"), (ic[list(SIGNALS)] > 0).mean()
    sec = {"IC: combination": newey_west_mean(ic["combination"])}
    for (k, s), r in m.items():
        if k != "universe":
            sec[f"{k} | {s}"] = newey_west_mean(r - m["universe", "long_only"] if s == "long_only" else r)
    sec = pd.DataFrame(sec).T
    sec["p_bh"] = adjust(sec["p"], "fdr_bh")
    perf = pd.DataFrame({" | ".join(k): summary(v, None) for k, v in res.items()}).T.rename(columns={"sharpe_net": "return_over_risk"})
    return {"primary": primary, "secondary": sec, "performance": perf, "ic_monthly": ic,
            "monthly_net_returns": pd.DataFrame({" | ".join(k): v for k, v in m.items()})}


def main():
    dev = pd.read_parquet(PROCESSED / "prices_development.parquet", columns=COLS)
    ex = pd.read_csv(PROCESSED / "exits.csv", parse_dates=["last_date"]).set_index("security_id")[["last_date", "final_return"]]
    if sys.argv[1:] == ["--rehearse"]:
        out = evaluate(dev, ex[ex["last_date"] < HOLDOUT_START], pd.Timestamp("2022-01-01"))
        known = pd.read_csv(ROOT / "results/factors/ic_monthly.csv", index_col=0, parse_dates=True)[NAMES]
        gap = (out["ic_monthly"][NAMES] - known.reindex(out["ic_monthly"].index)).abs().max().max()
        paid = pd.read_csv(ROOT / "results/portfolios/monthly_net_returns.csv", index_col=0)["momentum | long_only | equal"]
        mine = out["monthly_net_returns"]["momentum | long_only"]
        paid.index = pd.PeriodIndex(paid.index, freq="M")
        print("rehearsal months", len(out["ic_monthly"]), "| largest IC gap", gap,
              "| largest portfolio gap after month 1", (mine - paid.reindex(mine.index)).iloc[1:].abs().max())
        assert gap < 1e-10
        return
    if len(sys.argv) != 3 or sys.argv[1] not in ("--open", "--corrected"):
        sys.exit(__doc__)
    if sys.argv[1] == "--open" and LOG.exists():
        sys.exit("The holdout has already been opened. See docs/holdout_access.log.")
    full = pd.read_parquet(PROCESSED / "prices_including_holdout_SEALED.parquet", columns=COLS)
    pd.testing.assert_frame_equal(development_only(full).reset_index(drop=True), dev.reset_index(drop=True))
    p = pd.concat([dev, open_holdout(full, sys.argv[2])], ignore_index=True)
    out = evaluate(p, ex, HOLDOUT_START)
    end = f"{p['date'].max():%Y-%m-%d}"
    b = fetch_bars(["SPY"], "all", "", end)["SPY"].set_index("date")["close"].pct_change()
    b = b[b.index > pd.Timestamp("2024-01-02")]
    folder = ROOT / "results" / ("holdout" if sys.argv[1] == "--open" else "holdout_corrected")
    folder.mkdir(parents=True, exist_ok=True)
    for k, v in out.items():
        v.to_csv(folder / f"{k}.csv")
        if "monthly" not in k:
            print(f"\n{k}\n", v.round(4).to_string())
    print("\nSPY annual return", round((1 + b).prod() ** (252 / len(b)) - 1, 4), "| months", len(out["ic_monthly"]),
          "| share used", round((out["ic_monthly"]["used"] / out["ic_monthly"]["members"]).mean(), 4), "| end", end)


if __name__ == "__main__":
    main()
