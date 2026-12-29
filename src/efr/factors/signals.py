"""The three signals. Each uses only data up to the signal date, and higher means a higher expected return.

Inputs are wide tables of daily total returns: dates in rows, securities in columns, NaN where there is no price.
"""
from functools import partial

import numpy as np
import pandas as pd


def month_ends(dates: pd.DatetimeIndex) -> pd.DatetimeIndex:
    """Last trading day of each month."""
    s = pd.Series(dates, index=dates)
    return pd.DatetimeIndex(s.groupby([dates.year, dates.month]).last())


def total_return(ret: pd.DataFrame, start: pd.Timestamp, end: pd.Timestamp) -> pd.Series:
    """Compound return after `start` up to and including `end`. NaN unless priced on both days."""
    w = ret[(ret.index > start) & (ret.index <= end)]
    out = (1 + w).prod(min_count=1) - 1
    return out.where(ret.loc[end].notna() & ret.loc[:start].notna().any())


def momentum(ret: pd.DataFrame, ends: pd.DatetimeIndex, t: int, months: int = 12, skip: int = 1) -> pd.Series:
    return total_return(ret, ends[t - months], ends[t - skip]) if t >= months else pd.Series(np.nan, ret.columns)


def low_volatility(ret: pd.DataFrame, ends: pd.DatetimeIndex, t: int, window: int = 252, minimum: int = 200) -> pd.Series:
    w = ret.loc[:ends[t]].tail(window)
    return -w.std().where(w.notna().sum() >= minimum)


def reversal(ret: pd.DataFrame, ends: pd.DatetimeIndex, t: int) -> pd.Series:
    return -total_return(ret, ends[t - 1], ends[t]) if t >= 1 else pd.Series(np.nan, ret.columns)


def reversal_days(ret: pd.DataFrame, ends: pd.DatetimeIndex, t: int, days: int = 5) -> pd.Series:
    w = ret.loc[:ends[t]].tail(days)
    return -((1 + w).prod(min_count=days) - 1)


SIGNALS = {"momentum": momentum, "low_volatility": low_volatility, "reversal": reversal}

VARIANTS = {
    "momentum 3-1": partial(momentum, months=3), "momentum 6-1": partial(momentum, months=6), "momentum 9-1": partial(momentum, months=9),
    "momentum 12-0": partial(momentum, skip=0),
    "low volatility 63d": partial(low_volatility, window=63, minimum=50), "low volatility 126d": partial(low_volatility, window=126, minimum=100),
    "reversal 5d": reversal_days, "reversal 10d": partial(reversal_days, days=10),
}


def standardize(x: pd.Series) -> pd.Series:
    """z-score of the cross-sectional rank."""
    r = x.rank()
    return (r - r.mean()) / r.std()


def market_beta(ret: pd.DataFrame, market: pd.Series, end: pd.Timestamp, window: int = 252, minimum: int = 200) -> pd.Series:
    w = ret.loc[:end].tail(window)
    m = market.reindex(w.index)
    ok = w.notna() & m.notna().to_numpy()[:, None]
    n = ok.sum()
    x = ok.mul(m, axis=0).where(ok)
    y = w.where(ok)
    cov = (x * y).mean() - x.mean() * y.mean()
    return (cov / ((x ** 2).mean() - x.mean() ** 2)).where(n >= minimum)
