"""Run the preregistered robustness checks on development data and save tables. Loads no holdout data."""
from concurrent.futures import ProcessPoolExecutor

import pandas as pd
from run_factor_tests import load
from run_portfolios import NAMES, job

from efr.config import ROOT
from efr.evaluation.forward import forward_return
from efr.evaluation.performance import monthly
from efr.evaluation.stats import adjust, mean_difference, newey_west_mean, rank_ic, reality_check
from efr.evaluation.walkforward import ic_weights, pick_winner, ridge_weights
from efr.factors.signals import SIGNALS, VARIANTS, market_beta, month_ends, standardize
from efr.portfolio.construct import beta_scaled, buffered, decile_weights
from efr.portfolio.costs import CostModel

OUT = ROOT / "results" / "robustness"
FIRST, MIN_PAST = 12, 24


def episode(y):
    return "2017-2019" if y <= 2019 else str(y)


def main():
    ret, member, spy, exits = load()
    ends = month_ends(ret.index)
    after = lambda d: ret.index[ret.index.get_loc(d) + 1]
    zs, fwds, ics, days = [], [], [], []
    targets = {(k, d): {} for k in NAMES for d in ("quintile long-short", "beta-scaled long-short", "buffered long-only")}
    targets["universe", ""] = {}
    held = {k: set() for k in NAMES}
    for t in range(FIRST, len(ends) - 1):
        day = ends[t]
        live = member.columns[member.loc[day]]
        z = pd.DataFrame({k: f(ret, ends, t)[live] for k, f in SIGNALS.items()}).dropna().apply(standardize)
        fwd = forward_return(ret, day, ends[t + 1], exits)
        both = z.assign(combination=z.mean(axis=1))
        row = {k: rank_ic(both[k], fwd[both.index]) for k in NAMES}
        row |= {k: rank_ic(f(ret, ends, t)[live], fwd[live]) for k, f in VARIANTS.items()}
        zs.append(z), fwds.append(fwd[z.index]), ics.append(row), days.append(day)
        beta = market_beta(ret, spy, day)
        for k in NAMES:
            w = buffered(both[k], held[k])
            held[k] = set(w.index)
            targets[k, "buffered long-only"][after(day)] = w
            targets[k, "quintile long-short"][after(day)] = decile_weights(both[k], True, n=5)
            targets[k, "beta-scaled long-short"][after(day)] = beta_scaled(decile_weights(both[k], True), beta)
        targets["universe", ""][after(day)] = pd.Series(1 / len(live), live)
    ic = pd.DataFrame(ics, index=pd.DatetimeIndex(days, name="date"))

    tests = {}
    vol = spy.rolling(63).std()
    level = (1 + spy.fillna(0)).cumprod()
    stormy = {d: vol[d] > vol[:d].iloc[:-1].median() for d in days}
    up = {d: level[d] > level[:d].tail(200).mean() for d in days}
    regime = pd.DataFrame({"high volatility": stormy, "uptrend": up})
    detail = {}
    for s in regime:
        for k in NAMES:
            detail[f"{k}: {s}"] = r = mean_difference(ic[k], regime[s])
            tests[f"regime | {k}: {s} minus other"] = r
    for k in VARIANTS:
        tests[f"lookback | {k}"] = newey_west_mean(ic[k])

    with ProcessPoolExecutor(4) as ex:
        res = dict(zip(targets, ex.map(job, [(v, ret, exits, CostModel()) for v in targets.values()])))
    m = {k: monthly(v["net"]) for k, v in res.items()}
    turnover = {}
    for (k, d), r in m.items():
        if k == "universe":
            continue
        tests[f"design | {k}: {d}"] = newey_west_mean(r - m["universe", ""] if d == "buffered long-only" else r)
        turnover[f"{k}: {d}"] = res[k, d]["traded"].sum() / 2 / (len(res[k, d]) / 252)

    pool = ic[[*SIGNALS, *VARIANTS]]
    wf, chosen = [], []
    for i in range(MIN_PAST, len(ic)):
        best, a, b = pick_winner(pool, i), ic_weights(ic[list(SIGNALS)], i), ridge_weights(zs, fwds, i)
        chosen.append({"date": days[i], "winner": best, **a.add_prefix("ic weight "), **b.add_prefix("ridge ")})
        wf.append({"date": days[i], "pick the winner": pool[best].iloc[i], "IC-weighted": rank_ic(zs[i] @ a, fwds[i]),
                   "ridge": rank_ic(zs[i] @ b, fwds[i]), "equal weights (comparison)": ic["combination"].iloc[i]})
    wf = pd.DataFrame(wf).set_index("date")
    for k in ("pick the winner", "IC-weighted", "ridge"):
        tests[f"walk-forward | {k}"] = newey_west_mean(wf[k])

    tests = pd.DataFrame(tests).T[["mean", "t", "p", "ci_low", "ci_high", "months"]]
    tests["p_bh"] = adjust(tests["p"], "fdr_bh")
    rc = reality_check(ic)
    OUT.mkdir(parents=True, exist_ok=True)
    tables = {"tests": tests, "regimes": pd.DataFrame(detail).T, "ic_by_episode": ic[NAMES].groupby([episode(y) for y in ic.index.year]).mean(),
              "design_turnover": pd.Series(turnover, name="annual_turnover").to_frame(), "walk_forward_ic": wf,
              "walk_forward_choices": pd.DataFrame(chosen).set_index("date"), "ic_variants": ic, "reality_check": pd.Series(rc, name="value").to_frame()}
    for k, v in tables.items():
        v.to_csv(OUT / f"{k}.csv")
        if k not in ("walk_forward_ic", "walk_forward_choices", "ic_variants"):
            print(f"\n{k}\n", v.to_string(float_format=lambda x: f"{x:.4f}"))
    print("\ntests", len(tests), "| walk-forward means\n", wf.mean().round(4).to_string())
    print(pd.DataFrame(chosen)["winner"].value_counts().to_string())
    print("months high volatility", int(regime["high volatility"].sum()), "| uptrend", int(regime["uptrend"].sum()))


if __name__ == "__main__":
    main()
