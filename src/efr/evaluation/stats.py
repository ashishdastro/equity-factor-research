"""Significance tests and decile portfolios."""
import numpy as np
import pandas as pd
import statsmodels.api as sm
from statsmodels.stats.multitest import multipletests


def rank_ic(signal: pd.Series, forward: pd.Series) -> float:
    d = pd.concat([signal, forward], axis=1).dropna()
    return d.iloc[:, 0].rank().corr(d.iloc[:, 1].rank()) if len(d) > 2 else np.nan


def newey_west_mean(x: pd.Series, lags: int = 3) -> dict:
    x = pd.Series(x).dropna()
    f = sm.OLS(x.to_numpy(), np.ones(len(x))).fit(cov_type="HAC", cov_kwds={"maxlags": lags, "use_correction": True}, use_t=True)
    lo, hi = f.conf_int()[0]
    return {"mean": f.params[0], "t": f.tvalues[0], "p": f.pvalues[0], "ci_low": lo, "ci_high": hi, "months": len(x)}


def adjust(p: pd.Series, method: str) -> pd.Series:
    """method: "holm" or "fdr_bh"."""
    return pd.Series(multipletests(p, method=method)[1], index=p.index)


def buckets(signal: pd.Series, n: int = 10) -> pd.Series:
    """1 = lowest signal, n = highest."""
    return pd.qcut(signal.dropna().rank(method="first"), n, labels=range(1, n + 1)).astype(int)


def mean_difference(x: pd.Series, state: pd.Series, lags: int = 3) -> dict:
    """Mean of x when state is True minus when False, with Newey-West errors."""
    d = pd.concat([x.rename("x"), state.rename("s")], axis=1).dropna()
    f = sm.OLS(d["x"], sm.add_constant(d["s"].astype(float))).fit(cov_type="HAC", cov_kwds={"maxlags": lags, "use_correction": True}, use_t=True)
    lo, hi = f.conf_int().loc["s"]
    on = d["s"].astype(bool)
    return {"mean": f.params["s"], "t": f.tvalues["s"], "p": f.pvalues["s"], "ci_low": lo, "ci_high": hi, "months": len(d),
            "mean_true": d["x"][on].mean(), "mean_false": d["x"][~on].mean(), "months_true": int(on.sum())}


def reality_check(x: pd.DataFrame, draws: int = 5000, block: float = 3.0, seed: int = 0) -> dict:
    """Is the best column better than the best of equally many columns with zero mean? Stationary bootstrap of the largest t."""
    a = x.dropna().to_numpy()
    n = len(a)
    tstat = lambda s: s.mean(axis=0) / (s.std(axis=0, ddof=1) / n ** 0.5)
    seen, centered, rng = tstat(a), a - a.mean(axis=0), np.random.default_rng(seed)
    best = np.empty(draws)
    for k in range(draws):
        new = rng.random(n) < 1 / block
        new[0] = True
        starts = rng.integers(0, n, n)
        idx = np.empty(n, dtype=int)
        for i in range(n):
            idx[i] = starts[i] if new[i] else (idx[i - 1] + 1) % n
        best[k] = tstat(centered[idx]).max()
    return {"best": x.columns[seen.argmax()], "t": seen.max(), "p": (1 + (best >= seen.max()).sum()) / (draws + 1), "critical_5pct": np.quantile(best, 0.95)}
