"""Walk-forward choices. At month i, only months before i may be used."""
import numpy as np
import pandas as pd
from sklearn.linear_model import RidgeCV
from sklearn.model_selection import TimeSeriesSplit


def pick_winner(ic: pd.DataFrame, i: int) -> str:
    return ic.iloc[:i].mean().idxmax()


def ic_weights(ic: pd.DataFrame, i: int) -> pd.Series:
    w = ic.iloc[:i].mean().clip(lower=0)
    return w / w.sum() if w.sum() > 0 else pd.Series(1 / len(w), w.index)


def ridge_weights(z: list[pd.DataFrame], fwd: list[pd.Series], i: int) -> pd.Series:
    """Coefficients from past months only. The target is the centred percentile rank of next-month return."""
    x, y, month = [], [], []
    for m in range(i):
        d = z[m].join(fwd[m].rename("y")).dropna()
        x.append(d[z[m].columns].to_numpy())
        y.append(d["y"].rank(pct=True).to_numpy() - 0.5)
        month.append(np.full(len(d), m))
    x, y, month = np.vstack(x), np.concatenate(y), np.concatenate(month)
    cv = [(np.flatnonzero(np.isin(month, a)), np.flatnonzero(np.isin(month, b))) for a, b in TimeSeriesSplit(5).split(np.arange(i))]
    f = RidgeCV(alphas=np.logspace(0, 7, 15), fit_intercept=False, cv=cv).fit(x, y)
    return pd.Series(f.coef_, z[0].columns)
