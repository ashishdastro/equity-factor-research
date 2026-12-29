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


def beta_scaled(weights: pd.Series, beta: pd.Series, low: float = 0.5, high: float = 2.0) -> pd.Series:
    """Scale the long and the short side so that each has an estimated market beta of one, within limits."""
    out = weights.copy()
    for side in (weights > 0, weights < 0):
        w = weights[side]
        b = (w.abs() * beta.reindex(w.index).fillna(1.0)).sum() / w.abs().sum()
        out[side] = w * min(max(1 / b if b > 0 else high, low), high)
    return out


def buffered(score: pd.Series, held: set, enter: float = 0.10, stay: float = 0.30) -> pd.Series:
    """Equal weights on stocks in the top `enter` share, plus those already held that remain in the top `stay` share."""
    top = score.rank(ascending=False, method="first") / len(score)
    keep = top.index[(top <= enter) | ((top <= stay) & top.index.isin(held))]
    return pd.Series(1 / len(keep), keep)
