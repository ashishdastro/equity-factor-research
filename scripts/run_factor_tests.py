"""Run the preregistered factor tests on development data and save tables. Loads no holdout data."""
import numpy as np
import pandas as pd

from efr.config import HOLDOUT_START, PROCESSED, ROOT
from efr.evaluation.forward import forward_return
from efr.evaluation.stats import adjust, buckets, newey_west_mean, rank_ic
from efr.factors.signals import SIGNALS, market_beta, month_ends, standardize

OUT = ROOT / "results" / "factors"
NAMES = [*SIGNALS, "combination"]
HORIZONS = [1, 2, 3, 6, 12]


def load():
    p = pd.read_parquet(PROCESSED / "prices_development.parquet", columns=["date", "security_id", "ticker", "in_index", "ret"])
    if p["date"].max() >= HOLDOUT_START:
        raise RuntimeError("development file contains holdout dates")
    ret = p.pivot(index="date", columns="security_id", values="ret")
    member = p.pivot(index="date", columns="security_id", values="in_index").fillna(False).astype(bool)
    spy = pd.read_parquet(PROCESSED / "spy_development.parquet").set_index("date")["ret"]
    ex = pd.read_csv(PROCESSED / "exits.csv", parse_dates=["last_date"])
    return ret, member, spy, ex[ex["last_date"] < HOLDOUT_START].set_index("security_id")[["last_date", "final_return"]]


def main():
    ret, member, spy, exits = load()
    ends = month_ends(ret.index)
    first = 12                                                # 2017-01-31: needs the end of January 2016
    ic, ic_beta, ic_lag, deciles, corr, decay, cover, sets = ([] for _ in range(8))
    for t in range(first, len(ends) - 1):
        day, nxt = ends[t], ends[t + 1]
        live = member.columns[member.loc[day]]
        raw = pd.DataFrame({k: f(ret, ends, t)[live] for k, f in SIGNALS.items()})
        cover.append({"date": day, "members": len(live), "used": len(raw.dropna())})
        raw = raw.dropna()
        z = raw.apply(standardize)
        z["combination"] = z.mean(axis=1)

        fwd = forward_return(ret, day, nxt, exits)[z.index]
        beta = market_beta(ret, spy, day)[z.index]
        mkt = (1 + spy[(spy.index > day) & (spy.index <= nxt)]).prod() - 1
        start = ret.index[ret.index.get_loc(day) + 1]
        lagged = forward_return(ret, start, nxt, exits)[z.index]
        ic.append({"date": day, **{k: rank_ic(z[k], fwd) for k in NAMES}})
        ic_beta.append({"date": day, **{k: rank_ic(z[k], fwd - beta * mkt) for k in SIGNALS}})
        ic_lag.append({"date": day, **{k: rank_ic(z[k], lagged) for k in SIGNALS}})
        corr.append(z[list(SIGNALS)].corr().stack().rename(day))
        for k in NAMES:
            b = buckets(z[k])
            deciles.append(fwd.groupby(b).mean().rename((day, k)))
            sets.append({"date": day, "signal": k, "top": frozenset(b.index[b == 10])})
            for h in HORIZONS:
                if t + h < len(ends):
                    f = forward_return(ret, ends[t + h - 1], ends[t + h], exits).reindex(z.index)
                    decay.append({"date": day, "signal": k, "horizon": h, "ic": rank_ic(z[k], f)})

    OUT.mkdir(parents=True, exist_ok=True)
    ic, ic_beta, ic_lag = (pd.DataFrame(x).set_index("date") for x in (ic, ic_beta, ic_lag))
    dec = pd.DataFrame(deciles)
    dec.index = pd.MultiIndex.from_tuples(dec.index, names=["date", "signal"])
    spread = (dec[10] - dec[1]).unstack("signal")

    primary = pd.DataFrame({k: newey_west_mean(ic[k]) for k in SIGNALS}).T
    primary["ic_std"], primary["share_positive"] = ic.std(), (ic > 0).mean()
    primary["p_holm"] = adjust(primary["p"], "holm")
    sec = {f"decile spread: {k}": newey_west_mean(spread[k]) for k in SIGNALS}
    sec |= {f"beta-adjusted IC: {k}": newey_west_mean(ic_beta[k]) for k in SIGNALS}
    sec |= {f"one-day-lag IC: {k}": newey_west_mean(ic_lag[k]) for k in SIGNALS}
    sec |= {"IC: combination": newey_west_mean(ic["combination"]), "decile spread: combination": newey_west_mean(spread["combination"])}
    sec = pd.DataFrame(sec).T
    sec["p_bh"] = adjust(sec["p"], "fdr_bh")

    s = pd.DataFrame(sets).pivot(index="date", columns="signal", values="top")
    change = pd.DataFrame({k: [1 - len(a & b) / len(b) for a, b in zip(s[k], s[k][1:])] for k in NAMES}).mean()
    dk = pd.DataFrame(decay).groupby(["signal", "horizon"])["ic"].mean().unstack()
    tables = {"primary": primary, "secondary": sec, "ic_monthly": ic, "decile_mean_monthly": dec.groupby("signal").mean(),
              "spread_monthly": spread, "ic_decay": dk, "ic_by_year": ic.groupby(ic.index.year).mean(),
              "signal_correlation": pd.DataFrame(corr).mean().unstack(), "top_decile_change": change.rename("share_replaced").to_frame(),
              "coverage": pd.DataFrame(cover).set_index("date")}
    for k, v in tables.items():
        v.to_csv(OUT / f"{k}.csv")
        if k not in ("ic_monthly", "spread_monthly", "coverage"):
            print(f"\n{k}\n", v.astype(float).round(4).to_string())
    c = tables["coverage"]
    print("\ncoverage: used share mean", round((c.used / c.members).mean(), 4), "min", round((c.used / c.members).min(), 4), "| months", len(ic),
          ic.index[0].date(), ic.index[-1].date())


if __name__ == "__main__":
    np.seterr(all="ignore")
    main()
