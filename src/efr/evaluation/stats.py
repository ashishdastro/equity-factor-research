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
