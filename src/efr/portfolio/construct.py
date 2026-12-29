"""Target weights from a cross-section of scores."""
import pandas as pd

from ..evaluation.stats import buckets


def decile_weights(score: pd.Series, long_short: bool, vol: pd.Series | None = None, n: int = 10) -> pd.Series:
    """Long the top bucket (weights sum to 1); if long_short, also short the bottom one (sum to -1).

    Equal weights, or proportional to 1/vol when vol is given.
    """
    b = buckets(score, n)
    raw = pd.Series(1.0, b.index) if vol is None else 1 / vol.reindex(b.index)
    if raw.isna().any() or (raw <= 0).any():
        raise ValueError("every scored stock needs a positive volatility")
    top = raw[b == n]
    w = top / top.sum()
    if long_short:
        low = raw[b == 1]
        w = pd.concat([w, -low / low.sum()])
    return w
