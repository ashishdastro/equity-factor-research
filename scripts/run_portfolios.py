"""Run the preregistered portfolio backtests on development data and save tables. Loads no holdout returns."""
from concurrent.futures import ProcessPoolExecutor

import pandas as pd
from check_against_french import read
from run_factor_tests import load

from efr.config import PROCESSED, REFERENCE, ROOT
from efr.evaluation.performance import attribution, max_drawdown, monthly, summary
from efr.evaluation.stats import adjust, newey_west_mean
from efr.factors.signals import SIGNALS, month_ends, standardize
from efr.portfolio.backtest import run
from efr.portfolio.construct import decile_weights
from efr.portfolio.costs import CostModel

OUT = ROOT / "results" / "portfolios"
NAMES = [*SIGNALS, "combination"]


def build_targets(ret, member):
    ends = month_ends(ret.index)
    after = lambda d: ret.index[ret.index.get_loc(d) + 1]
    targets = {("universe", "long_only", "equal"): {}}
    for t in range(12, len(ends) - 1):
        day = ends[t]
        live = member.columns[member.loc[day]]
        z = pd.DataFrame({k: f(ret, ends, t)[live] for k, f in SIGNALS.items()}).dropna()
        vol = -z["low_volatility"]
        z = z.apply(standardize)
        z["combination"] = z.mean(axis=1)
        for k in NAMES:
            for side in ("long_only", "long_short"):
                for w in ("equal", "inverse_vol"):
                    targets.setdefault((k, side, w), {})[after(day)] = decile_weights(z[k], side == "long_short", vol if w == "inverse_vol" else None)
        targets["universe", "long_only", "equal"][after(day)] = pd.Series(1 / len(live), live)
    s = pd.Series(ret.index, ret.index)
    iso = ret.index.isocalendar()
    for day in s.groupby([iso.year.to_numpy(), iso.week.to_numpy()]).last():
        if day < ends[12] or day >= ret.index[-2]:
            continue
        w = ret.loc[:day].tail(5)[member.columns[member.loc[day]]]
        x = -((1 + w.dropna(axis=1)).prod() - 1)
        for side in ("long_only", "long_short"):
            targets.setdefault(("reversal_weekly", side, "equal"), {})[after(day)] = decile_weights(x, side == "long_short")
    return targets


def job(a):
    return run(*a)


def sector_table(targets):
    """Average sector weight of each equal-weighted long-only portfolio minus the universe's, using today's labels."""
    lab = pd.read_parquet(PROCESSED / "prices_including_holdout_SEALED.parquet", columns=["security_id", "ticker", "date", "in_index"])
    now = lab[(lab["date"] == lab["date"].max()) & lab["in_index"]].set_index("security_id")["ticker"]
    sec = pd.read_csv(REFERENCE / "sp500_current_sectors.csv", keep_default_na=False).set_index("Symbol")["GICS Sector"]
    sec = now.map(sec).dropna()
    rows = {}
    for k in ["universe", *NAMES]:
        m = [w.groupby(sec.reindex(w.index).fillna("(unlabelled)").to_numpy()).sum() for w in targets[k, "long_only", "equal"].values()]
        rows[k] = pd.DataFrame(m).fillna(0).mean()
    t = pd.DataFrame(rows).fillna(0)
    cover = 1 - t.loc["(unlabelled)"]
    t = t.drop("(unlabelled)") / cover                          # share of the labelled part
    out = t[NAMES].sub(t["universe"], axis=0)
    out["universe_weight"] = t["universe"]
    out.loc["share of weight with a label"] = cover.rename({"universe": "universe_weight"})
    return out


def main():
    ret, member, spy, exits = load()
    targets = build_targets(ret, member)
    half = exits.assign(final_return=exits["final_return"].replace(-1.0, -0.5))
    base = CostModel()
    jobs = {(k, "base"): (v, ret, exits, base) for k, v in targets.items()}
    for k, v in targets.items():
        if k[2] == "equal":
            jobs |= {(k, f"{b} bps"): (v, ret, exits, CostModel(b)) for b in (0, 5, 20)}
            jobs[k, "failures -50%"] = (v, ret, half, base)
    with ProcessPoolExecutor(4) as ex:
        res = dict(zip(jobs, ex.map(job, jobs.values())))

    ff = pd.concat([read("F-F_Research_Data_Factors"), read("F-F_Momentum_Factor"), read("F-F_ST_Reversal_Factor")], axis=1)
    rf = ff.pop("RF")
    uni = {s: monthly(res[("universe", "long_only", "equal"), s]["net"]) for s in ("base", "0 bps", "5 bps", "20 bps", "failures -50%")}
    score = lambda k, s: monthly(res[k, s]["net"]) - (uni[s] if k[1] == "long_only" else 0)

    perf, attr, prim, sec, sens = {}, {}, {}, {}, {}
    for k in targets:
        name = " | ".join(k)
        m = monthly(res[k, "base"]["net"])
        x = m - rf.reindex(m.index) if k[1] == "long_only" else m
        capm = attribution(x, ff[["Mkt-RF"]])
        perf[name] = summary(res[k, "base"], rf if k[1] == "long_only" else None) | {"beta": capm["Mkt-RF"]}
        attr[name] = attribution(x, ff)
        if k[0] == "universe":
            continue
        (prim if k[2] == "equal" and k[0] != "reversal_weekly" else sec)[name] = newey_west_mean(score(k, "base"))
        if k[2] == "equal":
            a, b = score(k, "0 bps").mean(), score(k, "20 bps").mean()
            sens[name] = {s: score(k, s).mean() * 12 for s in ("0 bps", "5 bps", "base", "20 bps", "failures -50%")}
            sens[name]["break_even_bps"] = 20 * a / (a - b) if a > 0 else float("nan")
    sp = spy[spy.index.isin(res[("universe", "long_only", "equal"), "base"].index)]
    sm = monthly(sp)
    e = sm - rf.reindex(sm.index)
    perf["SPY"] = {"annual_net": (1 + sp).prod() ** (252 / len(sp)) - 1, "annual_vol": sm.std() * 12 ** .5, "sharpe_net": e.mean() / e.std() * 12 ** .5,
                   "max_drawdown": max_drawdown(sp), "annual_turnover": 0, "annual_cost": 0, "beta": attribution(e, ff[["Mkt-RF"]])["Mkt-RF"]}

    prim, sec = pd.DataFrame(prim).T, pd.DataFrame(sec).T
    prim["p_holm"], sec["p_bh"] = adjust(prim["p"], "holm"), adjust(sec["p"], "fdr_bh")
    net = pd.DataFrame({" | ".join(k): res[k, "base"]["net"] for k in targets if k[2] == "equal"}).assign(SPY=sp)
    OUT.mkdir(parents=True, exist_ok=True)
    tables = {"performance": pd.DataFrame(perf).T, "primary": prim, "secondary": sec, "cost_sensitivity_annual": pd.DataFrame(sens).T,
              "attribution": pd.DataFrame(attr).T, "sector_tilt": sector_table(targets), "daily_net_returns": net,
              "monthly_net_returns": net.apply(monthly)}
    for k, v in tables.items():
        v.to_csv(OUT / f"{k}.csv")
        if "returns" not in k:
            print(f"\n{k}\n", v.round(4).to_string())
    print("\nmonths", len(sm), net.index[0].date(), net.index[-1].date(), "| rebalances", len(targets["momentum", "long_only", "equal"]))


if __name__ == "__main__":
    main()
